"""Narration: Piper (neural, offline), espeak-ng (robotic, offline) or silent (drafts)."""
import os
import shutil
import subprocess
import sys
import wave
from importlib.util import find_spec
from pathlib import Path

DEFAULT_VOICE = "en_US-lessac-medium"
VOICE_DIR = Path(os.environ.get("VIDEOAGENT_VOICES",
                                Path(__file__).resolve().parent.parent / "voices"))


class TTSError(RuntimeError):
    pass


def voice_path(voice):
    """Accept a path to a .onnx file or the name of a downloaded voice."""
    p = Path(voice)
    return p if p.suffix == ".onnx" else VOICE_DIR / f"{voice}.onnx"


def espeak_binary():
    return shutil.which("espeak-ng") or shutil.which("espeak")


def piper_ready(voice):
    model = voice_path(voice)
    return (find_spec("piper") is not None and model.is_file()
            and Path(f"{model}.json").is_file())


def pick_engine(engine, voice):
    if engine == "auto":
        if piper_ready(voice):
            return "piper"
        if espeak_binary():
            print("  note: Piper voice not found, using espeak-ng. "
                  "Run: python -m videoagent voices")
            return "espeak"
        raise TTSError("No voice available. Run 'python -m videoagent voices' to get a "
                       "Piper voice, install espeak-ng, or use --tts silent.")
    if engine == "piper" and not piper_ready(voice):
        raise TTSError(f"Piper or voice '{voice}' missing. Run: pip install -r "
                       "requirements.txt && python -m videoagent voices")
    if engine == "espeak" and not espeak_binary():
        raise TTSError("espeak-ng is not installed")
    return engine


def download_voice(voice):
    VOICE_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "piper.download_voices", voice,
                    "--data-dir", str(VOICE_DIR)], check=True)


def synthesize(text, out, engine, voice=DEFAULT_VOICE):
    out = Path(out)
    if engine == "piper":
        cmd = [sys.executable, "-m", "piper", "-m", str(voice_path(voice)), "-f", str(out)]
    elif engine == "espeak":
        cmd = [espeak_binary(), "-s", "160", "-w", str(out), "--stdin"]
    elif engine == "silent":
        seconds = max(1.5, len(text.split()) / 2.6)
        with wave.open(str(out), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(22050)
            w.writeframes(b"\0\0" * int(22050 * seconds))
        return
    else:
        raise TTSError(f"unknown TTS engine: {engine}")
    # Text goes through stdin so it can never be read as a command-line option.
    r = subprocess.run(cmd, input=text.encode("utf-8"), capture_output=True)
    if r.returncode or not out.is_file():
        raise TTSError(f"{engine} failed: {r.stderr.decode(errors='replace')[-600:]}")
