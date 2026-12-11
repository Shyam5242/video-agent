"""Command line: python -m videoagent <make|script|render|edit|voices|doctor>"""
import argparse
import re
import shutil
import sys
from importlib.util import find_spec
from pathlib import Path

from . import storyboard, tts, writer
from .ingest import read_source
from .render import render


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or "video"


def new_script(a):
    if not a.topic and not a.article:
        sys.exit("give a topic or --article FILE_OR_URL")
    article = read_source(a.article) if a.article else None
    board = writer.write(a.topic, article, a.writer, a.model, a.scenes, a.theme, a.aspect)
    project = Path(a.out or Path("projects") / slug(a.topic or board["title"]))
    path = project / "storyboard.json"
    if path.exists() and not a.force:
        sys.exit(f"{path} already exists. Use --force to overwrite it, or --out for a new folder.")
    storyboard.save(board, path)
    print(f"  storyboard: {path}")
    return project, board


def doctor(a):
    rows = [
        ("ffmpeg (required)", bool(shutil.which("ffmpeg"))),
        ("Pillow (required)", find_spec("PIL") is not None),
        ("Piper package", find_spec("piper") is not None),
        (f"Piper voice {a.voice}", tts.voice_path(a.voice).is_file()),
        ("espeak-ng (fallback voice)", bool(tts.espeak_binary())),
        ("Ollama running (local script writer)", writer.ollama_running()),
    ]
    for name, ok in rows:
        print(f"  [{'ok' if ok else '--'}] {name}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="videoagent", description="Topic or article in, MP4 out.")
    sub = p.add_subparsers(dest="cmd", required=True)

    def script_args(c):
        c.add_argument("topic", nargs="?")
        c.add_argument("--article", help="text/markdown/HTML file or URL")
        c.add_argument("--writer", choices=["auto", "ollama", "openai", "extract"], default="auto")
        c.add_argument("--model")
        c.add_argument("--scenes", type=int, default=6, choices=range(2, 16), metavar="2-15")
        c.add_argument("--theme", choices=storyboard.THEMES, default="midnight")
        c.add_argument("--aspect", choices=list(storyboard.ASPECTS), default="16:9")
        c.add_argument("--out", help="project folder (default: projects/<name>)")
        c.add_argument("--force", action="store_true", help="overwrite an existing storyboard")

    def voice_args(c):
        c.add_argument("--tts", choices=["auto", "piper", "espeak", "silent"], default="auto")
        c.add_argument("--voice", default=tts.DEFAULT_VOICE)

    c = sub.add_parser("make", help="write the script and render the video")
    script_args(c)
    voice_args(c)
    script_args(sub.add_parser("script", help="write storyboard.json only"))
    for name, text in (("render", "render a project's storyboard"),
                       ("edit", "open the web editor")):
        c = sub.add_parser(name, help=text)
        c.add_argument("project")
        voice_args(c)
        if name == "edit":
            c.add_argument("--port", type=int, default=8765)
    for name, text in (("voices", "download a Piper voice"), ("doctor", "check the setup")):
        sub.add_parser(name, help=text).add_argument("--voice", default=tts.DEFAULT_VOICE)

    a = p.parse_args(argv)
    try:
        if a.cmd == "script":
            new_script(a)
        elif a.cmd == "make":
            project, board = new_script(a)
            render(board, project / "video.mp4", a.tts, a.voice)
        elif a.cmd == "render":
            project = Path(a.project)
            render(storyboard.load(project / "storyboard.json"), project / "video.mp4",
                   a.tts, a.voice)
        elif a.cmd == "edit":
            from .editor import serve
            serve(a.project, a.port, a.tts, a.voice)
        elif a.cmd == "voices":
            tts.download_voice(a.voice)
        else:
            doctor(a)
    except (RuntimeError, ValueError, OSError) as e:
        sys.exit(f"error: {e}")
    except Exception as e:
        if a.cmd == "voices":
            sys.exit(f"error: voice download failed: {e}")
        raise


if __name__ == "__main__":
    main()
