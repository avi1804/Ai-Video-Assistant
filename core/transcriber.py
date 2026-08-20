import os
import requests
import whisper
from pydub import AudioSegment

# Sarvam's sync STT-translate API rejects audio longer than 30s.
# We slice each chunk into 25s pieces (with a 5s safety margin) before sending.
SARVAM_PIECE_SECONDS = 25

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
SARVAM_STT_TRANSLATE_URL = "https://api.sarvam.ai/speech-to-text-translate"
SARVAM_MODEL = os.getenv("SARVAM_STT_MODEL", "saaras:v2.5")

_model = None


def load_model(model_name: str = None):
    """
    Loads and caches the Whisper model.
    Falls back to environment variable WHISPER_MODEL or 'base'.
    Automatically cleans up and retries if model download was corrupted.
    """
    global _model
    target_model = model_name or WHISPER_MODEL

    if _model is None:
        print(f"Loading Whisper model: '{target_model}' ...")
        try:
            _model = whisper.load_model(target_model)
        except RuntimeError as e:
            if "checksum" in str(e).lower():
                print("Model file checksum mismatch (corrupted download). Removing corrupted cache and retrying...")
                cache_file = os.path.expanduser(f"~/.cache/whisper/{target_model}.pt")
                if os.path.exists(cache_file):
                    os.remove(cache_file)
                _model = whisper.load_model(target_model)
            else:
                raise e
        print("Whisper model loaded successfully.")
    return _model


def transcribe_chunk_whisper(chunk_path: str, language: str = None, model_name: str = None) -> str:
    model = load_model(model_name=model_name)
    kwargs = {"task": "transcribe"}
    if language:
        lang_clean = language.strip().lower()
        if lang_clean in ("english", "en"):
            kwargs["language"] = "en"
        elif lang_clean not in ("auto", "none"):
            kwargs["language"] = lang_clean

    result = model.transcribe(chunk_path, **kwargs)
    return result["text"].strip()


def _send_to_sarvam(piece_path: str) -> str:
    """Send one <=30s WAV file to Sarvam and return the English transcript."""
    api_key = os.getenv("SARVAM_API_KEY") or SARVAM_API_KEY
    if not api_key:
        raise RuntimeError("SARVAM_API_KEY is not set in environment / .env")

    headers = {"api-subscription-key": api_key}

    with open(piece_path, "rb") as f:
        files = {"file": (os.path.basename(piece_path), f, "audio/wav")}
        data = {"model": SARVAM_MODEL, "with_diarization": "false"}
        response = requests.post(
            SARVAM_STT_TRANSLATE_URL,
            headers=headers,
            files=files,
            data=data,
            timeout=120,
        )

    if not response.ok:
        print(f"\n❌ Sarvam returned {response.status_code}")
        print(f"Response body: {response.text}\n")
        response.raise_for_status()

    return response.json().get("transcript", "")


def transcribe_chunk_sarvam(chunk_path: str) -> str:
    """
    Sarvam sync API only accepts <=30s audio. We split this chunk into
    25-second pieces, send each separately, and join the transcripts.
    """
    audio = AudioSegment.from_wav(chunk_path)
    piece_ms = SARVAM_PIECE_SECONDS * 1000

    full_text = ""
    total_pieces = (len(audio) + piece_ms - 1) // piece_ms

    for i, start in enumerate(range(0, len(audio), piece_ms)):
        piece = audio[start : start + piece_ms]
        piece_path = f"{chunk_path}_sv_{i}.wav"
        piece.export(piece_path, format="wav")

        try:
            print(f"  → Sarvam piece {i + 1}/{total_pieces} ...")
            full_text += _send_to_sarvam(piece_path) + " "
        finally:
            if os.path.exists(piece_path):
                os.remove(piece_path)

    return full_text.strip()


def transcribe_chunk(
    chunk_path: str,
    language: str = "english",
    model_name: str = None,
) -> str:
    """
    Route one chunk to Whisper or Sarvam depending on language choice.
    - english  → Whisper (local model)
    - hinglish → Sarvam (translates to English while transcribing)
    """
    if language and language.lower() == "hinglish":
        return transcribe_chunk_sarvam(chunk_path)
    return transcribe_chunk_whisper(chunk_path, language=language, model_name=model_name)


def transcribe_all(
    chunks: list,
    language: str = "english",
    model_name: str = None,
) -> str:
    """
    Transcribes all audio chunks and returns the combined full text.
    """
    full_transcript = []
    engine = "Sarvam AI" if language and language.lower() == "hinglish" else "Whisper"
    print(f"Using {engine} for transcription.")

    for i, chunk in enumerate(chunks):
        print(f"Transcribing chunk {i + 1}/{len(chunks)}...")
        text = transcribe_chunk(chunk, language=language, model_name=model_name)
        full_transcript.append(text)

    print("Transcription complete.")
    return " ".join(full_transcript).strip()