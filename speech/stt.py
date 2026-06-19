# speech/stt.py
import os, uuid
import speech_recognition as sr
from faster_whisper import WhisperModel
from config_loader import load_config

config     = load_config()
model_size = config.get("speech", {}).get("whisper_model", "tiny")
model      = WhisperModel(model_size, device="cpu", compute_type="int8")

def listen_from_mic(timeout=7, phrase_limit=12) -> str:
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("[Mic] Listening...")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
        except sr.WaitTimeoutError:
            return ""

    tmp = os.path.join(os.environ.get("TEMP", "."), f"voice_{uuid.uuid4().hex}.wav")
    with open(tmp, "wb") as f:
        f.write(audio.get_wav_data())

    print("[STT] Transcribing...")
    segments, _ = model.transcribe(tmp, language="en")
    text        = " ".join(s.text for s in segments).strip()
    try:
        os.remove(tmp)
    except Exception:
        pass
    print(f"[STT] Heard: {text}")
    return text