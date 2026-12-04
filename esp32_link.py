"""Sends state words to the ESP32 that runs the LED show.

Protocol (Pi -> ESP32), one line per change, e.g. b"LISTENING\n":
    IDLE, LISTENING, PROCESSING, THINKING, SPEAKING
"""
import time

STATES = {"IDLE", "LISTENING", "PROCESSING", "THINKING", "SPEAKING"}


class LedLink:
    def __init__(self, port, baud):
        self.ser = None
        try:
            import serial  # pyserial
            self.ser = serial.Serial(port, baud, timeout=0.1)
            time.sleep(2)  # most ESP32 boards reboot when the port opens
            print(f"[led] connected to ESP32 on {port}")
        except Exception as e:
            print(f"[led] ESP32 not connected ({e}); states will only be printed")

    def send(self, state):
        assert state in STATES, state
        print(f"[led] -> {state}")
        if self.ser:
            try:
                self.ser.write((state + "\n").encode())
            except Exception as e:
                print(f"[led] write failed: {e}")

    def close(self):
        if self.ser:
            self.ser.close()
