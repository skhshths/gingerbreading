"""Settings for the Talk-to-Santa Pi. Edit this file, not the code."""

# ---------- Audio devices ----------
# Part of each device's name, as shown by:  python santa.py --list-devices
# None = use the system default device.
MIC_NAME = None        # e.g. "USB PnP" for the FIFINE K669B
SPEAKER_NAME = None    # e.g. "UACDemo" or "USB Audio" for the Adafruit speaker

MIC_GAIN = 4.0         # Software boost. Raise if recordings are quiet, lower if they distort.
MIN_RECORD_S = 0.6     # Ignore taps shorter than this (accidental presses)
MAX_RECORD_S = 15      # Stop recording after this long even if the button is still held

# ---------- Push-to-talk button ----------
# Wire a momentary button between this GPIO pin and GND (no resistor needed).
BUTTON_GPIO = 17       # BCM numbering -> physical pin 11. GND is physical pin 9.

# ---------- ESP32 (LED controller) ----------
# The Pi is the master: it sends one word + newline per state change.
ESP32_PORT = "/dev/ttyUSB0"   # Sometimes /dev/ttyACM0. Check with: ls /dev/tty{USB,ACM}*
ESP32_BAUD = 115200

# ---------- Conversation ----------
RESET_AFTER_IDLE_S = 90   # New visitor: forget the conversation after this many idle seconds
MAX_HISTORY_MESSAGES = 10 # How many recent messages Santa remembers within one visitor

# ---------- OpenAI (Sam's part) ----------
# API key comes from the OPENAI_API_KEY environment variable, never from this file.
# Model names change over time: check https://platform.openai.com/docs/models
STT_MODEL = "gpt-4o-mini-transcribe"   # speech -> text
CHAT_MODEL = "gpt-4o-mini"             # text -> Santa's reply
TTS_MODEL = "gpt-4o-mini-tts"          # reply -> speech
TTS_VOICE = "onyx"                     # a deep voice; try others
TTS_RATE = 24000                       # OpenAI "pcm" output is 24 kHz, 16-bit, mono

SANTA_PROMPT = """You are Santa Claus at a holiday exhibit, talking out loud with visitors,
many of them young children. Be warm, jolly and playful ("Ho ho ho!").
Keep every reply to 1-3 short sentences, because it will be spoken aloud.
Never ask for or repeat personal details such as full names, addresses, schools or phone numbers.
Don't promise specific gifts; say you'll see what the elves can do.
Keep everything kind and appropriate for kids. If you didn't understand, ask them to say it again."""

FALLBACK_LINE = "Ho ho ho! My ears are full of snow. Could you say that again?"
