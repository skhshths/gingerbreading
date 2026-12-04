"""Santa's brain: speech-to-text, reply, text-to-speech.

This is Sam's part. Any replacement just needs these four methods:
    reset()                      -> start fresh for a new visitor
    transcribe(wav_bytes) -> str -> what the visitor said ("" if nothing)
    reply(text) -> str           -> what Santa says back
    speak(text) -> (audio, rate) -> float32 mono numpy array + sample rate
"""
import io

import config
from audio_io import pcm16_to_float


class OpenAIBrain:
    def __init__(self):
        from openai import OpenAI
        self.client = OpenAI()  # reads OPENAI_API_KEY from the environment
        self.reset()

    def reset(self):
        self.history = []
        print("[brain] new visitor, conversation reset")

    def transcribe(self, wav_bytes):
        f = io.BytesIO(wav_bytes)
        f.name = "visitor.wav"  # the API uses the extension to detect the format
        result = self.client.audio.transcriptions.create(model=config.STT_MODEL, file=f)
        return result.text.strip()

    def reply(self, text):
        self.history.append({"role": "user", "content": text})
        self.history = self.history[-config.MAX_HISTORY_MESSAGES:]
        messages = [{"role": "system", "content": config.SANTA_PROMPT}] + self.history
        result = self.client.chat.completions.create(
            model=config.CHAT_MODEL, messages=messages, max_tokens=150,
        )
        answer = result.choices[0].message.content.strip()
        self.history.append({"role": "assistant", "content": answer})
        return answer

    def speak(self, text):
        result = self.client.audio.speech.create(
            model=config.TTS_MODEL, voice=config.TTS_VOICE,
            input=text, response_format="pcm",  # raw 24 kHz 16-bit mono
        )
        return pcm16_to_float(result.content), config.TTS_RATE
