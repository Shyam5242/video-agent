"""Storyboard -> MP4. One clip per scene, cached, then joined without re-encoding."""
import hashlib
import json
import shutil
import subprocess
import wave
from pathlib import Path

from . import tts, visuals

FPS = 30
RATE = 44100
TAIL = 0.6   # pause after each scene's narration, seconds
FADE = 0.25


class RenderError(RuntimeError):
    pass


def ffmpeg(*args):
    if not shutil.which("ffmpeg"):
        raise RenderError("ffmpeg is not installed or not on PATH")
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *map(str, args)],
                       capture_output=True)
    if r.returncode:
        raise RenderError(f"ffmpeg failed: {r.stderr.decode(errors='replace')[-800:]}")


def _key(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


def _duration(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def _narration(text, work, engine, voice):
    """Synthesize, then pad to a whole number of video frames so sound never drifts."""
    voice_id = voice if engine == "piper" else ""
    out = work / f"a-{_key(text, engine, voice_id, TAIL)}.wav"
    if not out.exists():
        raw, tmp = out.with_suffix(".raw.wav"), out.with_suffix(".tmp.wav")
        tts.synthesize(text, raw, engine, voice)
        frames = int((_duration(raw) + TAIL) * FPS) + 1
        ffmpeg("-i", raw, "-af", f"aresample={RATE},apad,atrim=end_sample={frames * RATE // FPS}",
               "-ac", "1", "-c:a", "pcm_s16le", tmp)
        raw.unlink()
        tmp.replace(out)
    return out


def _clip(scene, board, index, seconds, work):
    # The drawing depends on theme, shape, position and the scene's on-screen text.
    shown = {k: scene[k] for k in ("layout", "heading", "points")}
    source = Path(visuals.__file__).read_text(encoding="utf-8")
    key = _key(shown, board["title"], board["theme"], board["aspect"], index,
               len(board["scenes"]), round(seconds, 4), source)
    out = work / f"v-{key}.mp4"
    if not out.exists():
        png, tmp = work / f"v-{key}.png", work / f"v-{key}.tmp.mp4"
        visuals.draw_scene(scene, board, index, png)
        frames = round(seconds * FPS)
        ffmpeg("-framerate", FPS, "-i", png, "-vf",
               f"format=yuv420p,loop=-1:1,trim=end_frame={frames},"
               f"{f'fade=in:d={FADE},' if index else ''}fade=out:st={seconds - FADE:.3f}:d={FADE}",
               "-r", FPS, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
               "-pix_fmt", "yuv420p", tmp)
        tmp.replace(out)
    return out


def _concat(files, out):
    listing = out.with_suffix(".txt")
    listing.write_text("".join(f"file '{f.name}'\n" for f in files), encoding="utf-8")
    ffmpeg("-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", out)


def _stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def subtitles(texts, durations):
    """SRT cues of up to ~12 words, timed in proportion to their length."""
    cues, start = [], 0.0
    for text, length in zip(texts, durations):
        words = text.split()
        chunks = [" ".join(words[i:i + 12]) for i in range(0, len(words), 12)]
        speech, t = max(length - TAIL, 0.5), start
        chars = sum(map(len, chunks))
        for chunk in chunks:
            end = t + speech * len(chunk) / chars
            cues.append(f"{len(cues) + 1}\n{_stamp(t)} --> {_stamp(end)}\n{chunk}\n")
            t = end
        start += length
    return "\n".join(cues)


def render(board, out, engine="auto", voice=tts.DEFAULT_VOICE, log=print):
    out = Path(out).resolve()
    work = out.parent / "work"
    work.mkdir(parents=True, exist_ok=True)
    engine = tts.pick_engine(engine, voice)
    audio, clips, durations = [], [], []
    for i, scene in enumerate(board["scenes"]):
        log(f"  scene {i + 1}/{len(board['scenes'])}: {scene['heading'] or scene['layout']}")
        wav = _narration(scene["narration"], work, engine, voice)
        seconds = _duration(wav)
        audio.append(wav)
        durations.append(seconds)
        clips.append(_clip(scene, board, i, seconds, work))

    video, sound = work / "joined.mp4", work / "joined.wav"
    _concat(clips, video)
    _concat(audio, sound)
    srt = out.with_suffix(".srt")
    srt.write_text(subtitles([s["narration"] for s in board["scenes"]], durations),
                   encoding="utf-8")
    tmp = out.with_suffix(".tmp.mp4")
    ffmpeg("-i", video, "-i", sound, "-i", srt, "-map", "0:v", "-map", "1:a", "-map", "2:s",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-c:s", "mov_text",
           "-movflags", "+faststart", tmp)
    tmp.replace(out)
    log(f"  done: {out} ({sum(durations):.1f}s)")
    return out
