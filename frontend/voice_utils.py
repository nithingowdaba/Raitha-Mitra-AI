"""
voice_utils.py
==============
Text-to-Speech  : gTTS  (supports English + Kannada)
Speech-to-Text  : SpeechRecognition + Google Web Speech API (free, no key needed)

Both work offline for TTS playback; STT needs internet for Google recognition.
"""

import io
import base64
import logging
import tempfile
import os

log = logging.getLogger(__name__)

# ── Text to Speech ────────────────────────────────────────────────────────────
def text_to_speech(text: str, lang: str = "english") -> str | None:
    """
    Convert text to speech using gTTS.
    Returns base64-encoded MP3 string for embedding in HTML audio player.
    Returns None if gTTS is not installed or fails.

    lang: "english" → "en"  |  "kannada" → "kn"
    """
    try:
        from gtts import gTTS

        # Clean text — remove markdown symbols before speaking
        import re
        clean = re.sub(r"[🏆💰✅📄📍📞🔜📌⚠️🌾👨‍🌾*_#\-]", "", text)
        clean = re.sub(r"\s+", " ", clean).strip()

        # Limit to first 800 chars to avoid very long audio
        if len(clean) > 800:
            clean = clean[:800] + "..."

        lang_code = "kn" if lang == "kannada" else "en"
        tts = gTTS(text=clean, lang=lang_code, slow=False)

        # Save to bytes buffer
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)

        audio_b64 = base64.b64encode(buf.read()).decode("utf-8")
        return audio_b64

    except ImportError:
        log.warning("gTTS not installed. Run: pip install gtts")
        return None
    except Exception as e:
        log.warning(f"TTS error: {e}")
        return None


def get_audio_html(audio_b64: str) -> str:
    """Returns an HTML audio player that autoplays the base64 MP3."""
    return f"""
    <audio autoplay controls style="width:100%; margin-top:8px; border-radius:8px;">
        <source src="data:audio/mp3;base64,{audio_b64}" type="audio/mp3">
    </audio>
    """


# ── Speech to Text ────────────────────────────────────────────────────────────
def speech_to_text(lang: str = "english") -> dict:
    """
    Records from microphone and converts to text using Google Web Speech API.
    Returns:
        { "success": True,  "text": "recognized text" }
        { "success": False, "error": "error message"  }

    lang: "english" → "en-IN"  |  "kannada" → "kn-IN"
    """
    try:
        import speech_recognition as sr

        lang_code = "kn-IN" if lang == "kannada" else "en-IN"
        recognizer = sr.Recognizer()

        # Adjust for ambient noise automatically
        recognizer.energy_threshold = 300
        recognizer.dynamic_energy_threshold = True
        recognizer.pause_threshold = 1.0   # wait 1 sec of silence before stopping

        with sr.Microphone() as source:
            log.info(f"Listening... (lang={lang_code})")
            # Adjust for ambient noise for 0.5 seconds
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            # Listen with 8 second timeout, 10 second phrase limit
            audio = recognizer.listen(source, timeout=8, phrase_time_limit=10)

        # Use Google Web Speech API (free, no API key needed)
        text = recognizer.recognize_google(audio, language=lang_code)
        return {"success": True, "text": text}

    except ImportError:
        return {"success": False, "error": "SpeechRecognition not installed. Run: pip install SpeechRecognition pyaudio"}
    except Exception as e:
        err = str(e)
        # Give user-friendly messages
        if "timeout" in err.lower() or "WaitTimeoutError" in err:
            return {"success": False, "error": "No speech detected. Please try again."}
        elif "UnknownValueError" in err or "understand" in err.lower():
            return {"success": False, "error": "Could not understand. Please speak clearly and try again."}
        elif "RequestError" in err:
            return {"success": False, "error": "Internet connection needed for voice recognition. Please check your connection."}
        else:
            return {"success": False, "error": f"Voice error: {err}"}
