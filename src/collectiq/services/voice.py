"""Multilingual script generation, eSpeak NG synthesis, and Windows SAPI playback."""

from __future__ import annotations

import ctypes as c
import hashlib
import io
import json
import locale
import sys
import wave
from datetime import date
from typing import Any

from collectiq.core.config import LANGUAGE_CODES, MONTH_NAMES
from collectiq.core.paths import get_demo_audio_dir

LANG = LANGUAGE_CODES
MONTHS = {code: " ".join(names) for code, names in MONTH_NAMES.items()}


def script(
    lang: str,
    trader: str,
    amount: int,
    due: str,
    revised: bool,
    band: str,
) -> str:
    """Build a spoken reminder script in English, Tamil, or Hindi."""
    due_date = date.fromisoformat(due)
    month_label = MONTH_NAMES[lang][due_date.month - 1]
    when = f"{due_date.day} {month_label} {due_date.year}"
    high = band == "High"
    if lang == "ta":
        label = "திருத்தப்பட்ட கடைசி தேதி" if revised else "கடைசி தேதி"
        request = (
            "தயவுசெய்து பணம் செலுத்தும் தேதியை உறுதிப்படுத்தவும்."
            if high
            else "தயவுசெய்து உரிய நேரத்தில் செலுத்தவும்."
        )
        return (
            f"வணக்கம், {trader}. இது ஒரு தானியங்கி நினைவூட்டல். "
            f"நிலுவைத் தொகை {amount} ரூபாய். {label} {when}. {request} நன்றி."
        )
    if lang == "hi":
        label = "संशोधित अंतिम तिथि" if revised else "अंतिम तिथि"
        request = (
            "कृपया भुगतान की तारीख की पुष्टि करें।"
            if high
            else "कृपया समय पर भुगतान करें।"
        )
        return (
            f"नमस्कार, {trader}। यह एक स्वचालित अनुस्मारक है। "
            f"बकाया राशि {amount} रुपये है। {label} {when} है। {request} धन्यवाद।"
        )
    label = "revised due date" if revised else "due date"
    request = "Please confirm your payment date." if high else "Please pay by that date."
    return (
        f"Hello, Trader {trader}. This is an automated reminder. "
        f"Your outstanding balance is {amount} rupees. The {label} is {when}. "
        f"{request} Thank you."
    )


def render(lang: str, text: str) -> bytes:
    """Synthesize speech locally into a 16-bit mono PCM WAV using eSpeak NG."""
    import espeakng_loader as loader

    lib = c.CDLL(loader.get_library_path())
    rate = lib.espeak_Initialize(2, 0, loader.get_data_path().encode(), 0x8000)
    if rate <= 0 or lib.espeak_SetVoiceByName(lang.encode()) != 0:
        raise RuntimeError("Voice unavailable")
    lib.espeak_SetParameter(1, 145, 0)
    chunks: list[bytes] = []

    @c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_int, c.c_void_p)
    def collect(ptr: int | None, count: int, events: int | None) -> int:
        if ptr and count:
            chunks.append(c.string_at(ptr, count * 2))
        return 0

    lib.espeak_SetSynthCallback(collect)
    encoded = text.encode()
    if (
        lib.espeak_Synth(encoded, c.c_size_t(len(encoded) + 1), 0, 1, 0, 1, None, None)
        or not chunks
    ):
        raise RuntimeError("Audio generation failed")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setparams((1, 2, rate, 0, "NONE", "NONE"))
        wav_file.writeframes(b"".join(chunks))
    return buffer.getvalue()


def windows_voice(lang: str, text: str, speaker: Any = None) -> str:
    """Speak plain text synchronously via Windows SAPI, preferring Indian voices."""
    if speaker is None:
        from win32com.client import Dispatch

        speaker = Dispatch("SAPI.SpVoice")
    voices = speaker.GetVoices()
    matches: list[tuple[str, Any]] = []
    for index in range(voices.Count):
        token = voices.Item(index)
        try:
            for code in token.GetAttribute("Language").split(";"):
                region = locale.windows_locale.get(int(code, 16), "")
                if region.split("_")[0] == lang:
                    matches.append((region, token))
        except Exception:
            continue
    if not matches:
        raise LookupError("No matching desktop voice")
    region, token = min(matches, key=lambda item: item[0] != f"{lang}_IN")
    speaker.Voice = token
    speaker.Rate = -1
    speaker.Speak(text, 16)  # Plain text, synchronous
    return region


def play(lang: str, text: str, mode: str, custom: str, audio: Any) -> str:
    """Play a reminder using a custom recording, Windows SAPI, or offline WAV."""
    if mode == "Recording":
        audio.PlaySound(custom, audio.SND_FILENAME | audio.SND_NODEFAULT)
        return "Recording completed"
    reason = ""
    if mode == "Windows":
        try:
            region = windows_voice(lang, text)
            return "Windows completed · " + region
        except ImportError:
            reason = "Windows driver missing. Run Start.bat. "
        except LookupError:
            reason = "No matching Windows voice. "
        except Exception as error:
            detail = getattr(error, "hresult", type(error).__name__)
            reason = f"Windows speech error {detail}. "
    digest = hashlib.sha256(text.encode()).hexdigest()
    clip = get_demo_audio_dir() / f"{digest}.wav"
    sound = clip.read_bytes() if clip.exists() else render(lang, text)
    audio.PlaySound(sound, audio.SND_MEMORY | audio.SND_NODEFAULT)
    return reason + "Offline playback completed"


if __name__ == "__main__":
    try:
        import winsound

        message = play(*json.loads(sys.stdin.buffer.read()), winsound)
    except Exception as error:
        message = (
            f"Playback failed ({type(error).__name__}). "
            "Check sound output or select a PCM WAV."
        )
        sys.stdout.buffer.write(message.encode())
        sys.exit(1)
    sys.stdout.buffer.write(message.encode())
