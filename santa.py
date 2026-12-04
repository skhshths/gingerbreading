"""Talk-to-Santa main loop for Raspberry Pi 5.

Hold the button -> talk -> release -> Santa answers through the speaker,
while the ESP32 gets a state word for each step so the LEDs can follow along.

    python santa.py --list-devices      # find mic/speaker names for config.py
    python santa.py --echo --keyboard   # hardware test: record, play it back (Enter key)
    python santa.py --echo              # same, using the GPIO button
    python santa.py                     # full Santa (needs OPENAI_API_KEY)
"""
import argparse
import time

import config
import audio_io
from esp32_link import LedLink


# ---------- push-to-talk input ----------
class GpioButton:
    def __init__(self, pin):
        from gpiozero import Button
        self.button = Button(pin, pull_up=True, bounce_time=0.05)

    def wait_for_press(self):
        self.button.wait_for_press()

    def wait_for_release(self, timeout):
        self.button.wait_for_release(timeout=timeout)


class KeyboardButton:
    """For testing over SSH without wiring a button."""

    def wait_for_press(self):
        input("\nPress Enter and start talking...")

    def wait_for_release(self, timeout):
        input("Recording... press Enter to stop.")


# ---------- main loop ----------
def run(echo_mode, use_keyboard):
    mic = audio_io.find_device(config.MIC_NAME, "input")
    speaker = audio_io.find_device(config.SPEAKER_NAME, "output")
    recorder = audio_io.Recorder(mic, gain=config.MIC_GAIN)
    button = KeyboardButton() if use_keyboard else GpioButton(config.BUTTON_GPIO)
    leds = LedLink(config.ESP32_PORT, config.ESP32_BAUD)

    brain = None
    if not echo_mode:
        from brain import OpenAIBrain
        brain = OpenAIBrain()

    print(f"[mic] recording at {recorder.rate} Hz  |  mode: {'echo' if echo_mode else 'santa'}")
    last_activity = time.time()
    leds.send("IDLE")

    try:
        while True:
            button.wait_for_press()

            # A long gap means a new visitor walked up: forget the old chat.
            if brain and time.time() - last_activity > config.RESET_AFTER_IDLE_S:
                brain.reset()

            # 1) Record while the button is held (button = mute when released)
            leds.send("LISTENING")
            recorder.start()
            button.wait_for_release(timeout=config.MAX_RECORD_S)
            audio = recorder.stop()
            last_activity = time.time()

            seconds = len(audio) / recorder.rate
            if seconds < config.MIN_RECORD_S:
                print(f"[mic] too short ({seconds:.1f}s), ignoring")
                leds.send("IDLE")
                continue
            print(f"[mic] got {seconds:.1f}s of audio")

            try:
                if echo_mode:
                    # Hardware test: play the recording straight back
                    leds.send("SPEAKING")
                    audio_io.play(audio, recorder.rate, speaker)
                else:
                    # 2) Speech -> text
                    leds.send("PROCESSING")
                    heard = brain.transcribe(audio_io.to_wav_bytes(audio, recorder.rate))
                    print(f"[visitor] {heard!r}")

                    # 3) Text -> Santa's reply -> speech
                    leds.send("THINKING")
                    answer = brain.reply(heard) if heard else config.FALLBACK_LINE
                    print(f"[santa] {answer}")
                    speech, rate = brain.speak(answer)

                    # 4) Play it
                    leds.send("SPEAKING")
                    audio_io.play(speech, rate, speaker)
            except Exception as e:
                # Wi-Fi drop, API error, etc. Don't crash the exhibit.
                print(f"[error] {type(e).__name__}: {e}")

            leds.send("IDLE")
            last_activity = time.time()

    except KeyboardInterrupt:
        print("\nbye!")
    finally:
        leds.send("IDLE")
        leds.close()


def main():
    p = argparse.ArgumentParser(description="Talk-to-Santa")
    p.add_argument("--list-devices", action="store_true", help="show audio devices and exit")
    p.add_argument("--echo", action="store_true", help="test mode: play recordings back, no API")
    p.add_argument("--keyboard", action="store_true", help="use Enter key instead of GPIO button")
    args = p.parse_args()

    if args.list_devices:
        audio_io.list_devices()
        return
    run(echo_mode=args.echo, use_keyboard=args.keyboard)


if __name__ == "__main__":
    main()
