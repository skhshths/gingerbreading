# Talk to Santa 🎅

Code for the Raspberry Pi 5 in the gingerbread "Talk to Santa" exhibit.
A visitor **holds a button and talks**, then lets go. Santa answers out loud through the speaker.
At each step the Pi tells the **ESP32**, which runs the LED show, what's happening, so the lights stay in sync.

```
 visitor holds button          Pi records mic           Pi -> OpenAI            Pi plays reply
 ───────────────────►  LISTENING ───────────► PROCESSING ──► THINKING ──► SPEAKING ──► IDLE
                            (ESP32 gets each state word over USB serial)
```

| Event | Pi sends to ESP32 |
|---|---|
| Waiting for a visitor | `IDLE` |
| Button held (mic on) | `LISTENING` |
| Turning speech into text | `PROCESSING` |
| Writing Santa's reply and generating his voice | `THINKING` |
| Santa talking | `SPEAKING` |
| Done | `IDLE` |

---

## Who owns what

| File | What it does | Owner |
|---|---|---|
| `santa.py` | Main loop: button → record → brain → play, and sends LED states | Oliver |
| `audio_io.py` | USB mic recording, speaker playback, resampling, WAV conversion | Oliver |
| `esp32_link.py` | Sends state words to the ESP32 over USB serial | Oliver (protocol agreed with Shannon) |
| `brain.py` | Speech-to-text, Santa's reply, text-to-speech (OpenAI) | Sam |
| `config.py` | All settings: device names, pins, models, Santa's personality | everyone |

Sam can rewrite `brain.py` however he likes as long as it keeps these 4 methods:
`reset()`, `transcribe(wav_bytes) -> str`, `reply(text) -> str`, `speak(text) -> (audio, rate)`.

---

## Hardware

- Raspberry Pi 5, with the official 27W USB-C supply or a battery bank that can deliver 5V/5A (see Power)
- USB microphone: FIFINE K669B, or the Adafruit Mini USB Microphone for close-up use
- USB speaker: Adafruit Mini External USB Stereo Speaker (product 3369)
- 1 momentary push button (an arcade button works great)
- ESP32 with the LEDs, connected to the Pi by USB cable

### Button wiring
Connect the button between **GPIO17 (physical pin 11)** and **GND (physical pin 9)**.
You don't need a resistor, because the code turns on the Pi's internal pull-up.
To use a different pin, change `BUTTON_GPIO` in `config.py`.

```
Pi pin 11 (GPIO17) ──── button ──── Pi pin 9 (GND)
```

The button also covers the "way to mute the microphone" item from the planning notes.
The mic only records **while the button is held**, so background chatter is never sent anywhere.

---

## Setup on the Pi

```bash
# System audio library that sounddevice needs
sudo apt update
sudo apt install -y libportaudio2

# Get the code onto the Pi (scp, git, or a USB stick), then:
cd ~/talk-to-santa

# Virtual environment. --system-site-packages keeps the Pi's built-in gpiozero/lgpio.
python3 -m venv --system-site-packages venv
source venv/bin/activate
pip install -r requirements.txt

# Let your user talk to the ESP32's serial port (log out and back in afterwards)
sudo usermod -aG dialout $USER
```

### 1. Find your audio devices
```bash
python santa.py --list-devices
```
Find the mic and the speaker in the list. Put part of each name into `config.py`:
```python
MIC_NAME = "USB PnP"       # whatever your mic shows up as
SPEAKER_NAME = "UACDemo"   # whatever your speaker shows up as
```

### 2. Hardware test (no internet or API key needed)
```bash
python santa.py --echo --keyboard
```
Press Enter, talk, then press Enter again. You should hear yourself played back through the speaker.
- **Too quiet?** Raise `MIC_GAIN` in `config.py` (try 6–10 for the Adafruit mini mic).
- **Distorted or crackly?** Lower `MIC_GAIN`.

Then test the real button:
```bash
python santa.py --echo
```

### 3. Full Santa
Sam gives you an OpenAI API key. Don't put it in any file that gets shared or committed.
```bash
export OPENAI_API_KEY="sk-..."
python santa.py
```
The terminal shows what it heard and what Santa said:
```
[led] -> LISTENING
[mic] got 2.8s of audio
[led] -> PROCESSING
[visitor] 'Hi Santa, are the reindeer ready?'
[led] -> THINKING
[santa] Ho ho ho! Rudolph has been practicing his nose glow all week!
[led] -> SPEAKING
[led] -> IDLE
```

Use `--keyboard` with any mode if the button isn't wired yet.

---

## Settings worth knowing (`config.py`)

| Setting | Default | What it does |
|---|---|---|
| `MIC_GAIN` | `4.0` | Software volume boost for the mic |
| `MIN_RECORD_S` | `0.6` | Taps shorter than this are ignored |
| `MAX_RECORD_S` | `15` | Recording stops automatically after this long |
| `RESET_AFTER_IDLE_S` | `90` | After this many idle seconds, Santa forgets the chat (a new visitor has arrived) |
| `MAX_HISTORY_MESSAGES` | `10` | How much of the current conversation Santa remembers |
| `SANTA_PROMPT` | see file | Santa's personality and the kid-safety rules |
| `STT_MODEL`, `CHAT_MODEL`, `TTS_MODEL`, `TTS_VOICE` | see file | OpenAI models and voice. Check the OpenAI docs, since model names change |

**Rotating visitors:** Santa doesn't tell voices apart. Instead, the conversation resets automatically after `RESET_AFTER_IDLE_S` seconds with no button presses.
At a busy table, lower that number to about 30.

---

## ESP32 protocol (for Shannon)

- Connection: USB serial, **115200 baud**
- The Pi sends one word followed by a newline: `IDLE`, `LISTENING`, `PROCESSING`, `THINKING`, `SPEAKING`
- The Pi is the master. The ESP32 only listens and never needs to reply.

Minimal Arduino sketch for the ESP32 side:
```cpp
String state = "IDLE";

void setup() {
  Serial.begin(115200);
  // FastLED / NeoPixel setup here
}

void loop() {
  if (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line.length()) state = line;
  }

  if      (state == "IDLE")       { /* gentle idle animation */ }
  else if (state == "LISTENING")  { /* temporal lobe lights up */ }
  else if (state == "PROCESSING") { /* Wernicke's area */ }
  else if (state == "THINKING")   { /* frontal lobe */ }
  else if (state == "SPEAKING")   { /* Broca's area */ }
}
```
Keep the animations non-blocking (use `millis()`, not `delay()`) so new states are read right away.

If the ESP32 isn't plugged in, `santa.py` still runs and just prints the states.
That makes it easy to test the audio without the LEDs.
If the port isn't `/dev/ttyUSB0`, run `ls /dev/tty{USB,ACM}*` and update `ESP32_PORT`.

---

## Run automatically on boot

So nobody has to SSH in on the day of the exhibit:

```bash
# Store the key where only root can read it
echo 'OPENAI_API_KEY=sk-...' | sudo tee /etc/santa.env
sudo chmod 600 /etc/santa.env

sudo nano /etc/systemd/system/santa.service
```
```ini
[Unit]
Description=Talk to Santa
After=network-online.target sound.target
Wants=network-online.target

[Service]
User=a
WorkingDirectory=/home/a/talk-to-santa
EnvironmentFile=/etc/santa.env
ExecStart=/home/a/talk-to-santa/venv/bin/python santa.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```
Change `User` and the paths if your username isn't `a`.
```bash
sudo systemctl enable --now santa
journalctl -u santa -f      # watch the live log
```

---

## Power

The planning notes say the exhibit may not be near an outlet.
- The Pi 5 wants **5V/5A**. Without a supply that says it can deliver that, it limits power to its USB ports, and the mic and speaker run from those ports. Many power banks can't provide 5V/5A, which causes low-power warnings and random reboots.
- Use a USB-C PD power bank rated for the Pi 5, or a UPS HAT made for the Pi 5. Test it with the full setup running for an hour before the event.
- The LEDs have their own 5V 10A supply (as in the notes). **Connect the LED supply's GND to the ESP32's GND**, and the ESP32 to the Pi over USB, so they all share a ground.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `No input device matching ...` | Run `--list-devices` and copy a part of the name exactly |
| Recording is silent | Check the mic's gain knob (on the FIFINE), raise `MIC_GAIN`, run `alsamixer` (F6 → mic → F4 capture) |
| `Invalid sample rate` | Shouldn't happen, since the code uses each device's native rate. Unplug and replug the device, then retry |
| Sound comes out of HDMI | Set `SPEAKER_NAME` in `config.py` |
| ESP32 not connected | Check `ESP32_PORT`, check you're in the `dialout` group, check the cable carries data (not charge-only) |
| `[error] APIConnectionError` | No internet. The Pi needs Wi-Fi at the venue (a phone hotspot works) |
| Santa cuts people off | Raise `MAX_RECORD_S` |
| Santa replies are too long | Edit `SANTA_PROMPT` or lower `max_tokens` in `brain.py` |

## Privacy note
Recordings exist only in memory while a request is processed. Nothing is saved to disk.
Audio is sent to OpenAI for transcription. Santa's prompt tells him never to ask kids for personal details.
