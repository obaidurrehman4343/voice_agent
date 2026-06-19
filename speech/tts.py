# # speech/tts.py
# # Guaranteed voice output: always speaks something, never silent.
# # Uses pyttsx3 (offline, no media player popup).

# import pyttsx3
# import re

# _engine = None

# def _get_engine():
#     """Initialise the TTS engine once."""
#     global _engine
#     if _engine is not None:
#         return _engine

#     eng = pyttsx3.init()
#     voices = eng.getProperty("voices")

#     # Prefer a female voice if available
#     for v in voices:
#         name = v.name.lower()
#         if any(x in name for x in ("zira", "jenny", "female", "david")):
#             eng.setProperty("voice", v.id)
#             break

#     eng.setProperty("rate", 160)
#     eng.setProperty("volume", 1.0)
#     _engine = eng
#     return eng


# def speak(text: str):
#     """Read text aloud. Falls back to a default message if input is empty."""
#     if not text or not text.strip():
#         print("[TTS] Received empty text, using fallback message.")
#         text = "I'm sorry, I didn't get that."   # <-- THIS GUARANTEES SOUND

#     # Clean LLM artifacts
#     text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
#     text = re.sub(r'\*+', '', text)
#     text = re.sub(r'#+\s*', '', text)
#     text = text.strip()

#     # If cleaning left nothing, fall back again
#     if not text:
#         print("[TTS] Text disappeared after cleaning, using fallback message.")
#         text = "I'm sorry, I didn't get that."

#     # Truncate for safety
#     if len(text) > 500:
#         text = text[:497] + "..."

#     print(f"[TTS] Speaking: {text[:80]}...")

#     try:
#         engine = _get_engine()
#         engine.say(text)
#         engine.runAndWait()
#     except Exception as e:
#         print(f"[TTS] Error during speech: {e}")
#         # Even if the engine crashes, you’ll still see the reply
#         print(f"\n{'='*40}\nThe assistant says:\n{text}\n{'='*40}")


# if __name__ == "__main__":
#     speak("Hello! Voice agent is working correctly. No media player will open.")
import pyttsx3
import re

def speak(text: str):
    if not text or not text.strip():
        return

    # Clean text — markdown, think tags, symbols hata do
    text = re.sub(r'<think.*?>.*?</think.*?>', '', text, flags=re.DOTALL)
    text = re.sub(r'\*+', '', text)
    text = re.sub(r'#+\s*', '', text)
    text = text.strip()

    if not text:
        return

    print(f"[TTS] {text[:80]}...")

    # Initialize a fresh engine every time to prevent SAPI5 runAndWait() bug
    engine = None
    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", 155)
        engine.setProperty("volume", 1.0)

        # Female voice prefer karo agar available ho
        voices = engine.getProperty("voices")
        for v in voices:
            if "zira" in v.name.lower() or "jenny" in v.name.lower() or "female" in v.name.lower():
                engine.setProperty("voice", v.id)
                break

        engine.say(text)
        engine.runAndWait()

    except Exception as e:
        print(f"[TTS] Error: {e}")
    finally:
        # Clean up engine to release SAPI5 COM objects
        if engine:
            try:
                del engine
            except:
                pass