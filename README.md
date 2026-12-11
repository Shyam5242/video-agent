# video-agent

Give it a topic or an article. It writes a script, narrates it with free offline
text-to-speech, draws a slide for each scene and exports an MP4 with `ffmpeg`.

```
topic / article / URL  ->  storyboard.json  ->  narration + slides  ->  video.mp4 + video.srt
                           (you can edit it)    (Piper)    (Pillow)     (ffmpeg)
```

## 1. Install the system tools

You need Python 3.10+, ffmpeg and git.

| System | Command |
|---|---|
| Ubuntu / Debian | `sudo apt install python3 python3-venv ffmpeg git` |
| macOS (Homebrew) | `brew install python ffmpeg git` |
| Windows | `winget install Python.Python.3.12 Gyan.FFmpeg Git.Git` then open a new terminal |

## 2. Set up the project

```bash
cd video-agent
python3 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On Windows use `python` wherever this file says `python3`.

## 3. Download a voice (once, needs internet)

```bash
python -m videoagent voices                              # en_US-lessac-medium
python -m videoagent voices --voice en_GB-alan-medium    # or another voice
python -m videoagent doctor                              # shows what is ready
```

Narration then runs fully offline. If Piper has no voice, `espeak-ng` is used when
installed (robotic, but fine for testing). `--tts silent` makes a soundless draft.

## 4. Make your first video

```bash
python -m videoagent make --article examples/article.md --writer extract --out projects/demo
```

The result is `projects/demo/video.mp4`. This needs no AI model.

## 5. Add an AI script writer (needed for topics)

Pick one. Without one, only articles work.

**A. Ollama (free, local).** Install it from <https://ollama.com>, then:

```bash
ollama pull llama3.2
python -m videoagent make "How do vaccines work?"
```

**B. Any OpenAI-compatible API** (may cost money):

```bash
export OPENAI_API_KEY=...          # PowerShell: $env:OPENAI_API_KEY="..."
export OPENAI_MODEL=...            # a model name your provider offers
export OPENAI_BASE_URL=...         # only if the provider is not OpenAI
python -m videoagent make "How do vaccines work?" --writer openai
```

**C. Your coding agent.** Open this folder in Claude Code, Codex, Cursor or similar
and say "make a video about X". `AGENTS.md` tells the agent how.

AI-written scripts can contain mistakes. Check facts before publishing.

## 6. Edit the video

```bash
python -m videoagent edit projects/demo
```

Open <http://127.0.0.1:8765>. Change headings, points, narration, layout, order,
theme or shape, then press **Save and render**. You can also edit
`projects/demo/storyboard.json` by hand and run:

```bash
python -m videoagent render projects/demo
```

Only changed scenes are rebuilt.

## Options

| Option | Values |
|---|---|
| `--article` | text, Markdown or HTML file, or a web page URL |
| `--writer` | `auto` (default), `ollama`, `openai`, `extract` |
| `--scenes` | 2 to 15 (default 6) |
| `--theme` | `midnight`, `paper`, `forest` |
| `--aspect` | `16:9`, `9:16` (Shorts, Reels), `1:1` |
| `--tts` | `auto`, `piper`, `espeak`, `silent` |
| `--out`, `--force` | project folder, overwrite its storyboard |

`script` instead of `make` writes the storyboard without rendering, so you can review it first.

## How it works

| File | Job |
|---|---|
| `videoagent/ingest.py` | read a file or web page |
| `videoagent/writer.py` | write the storyboard |
| `videoagent/storyboard.py` | check and save the storyboard |
| `videoagent/tts.py` | narration |
| `videoagent/visuals.py` | draw the slides |
| `videoagent/render.py` | build clips, join them, add sound and subtitles |
| `videoagent/editor.py`, `editor.html` | local web editor |

## Tests

```bash
python -m unittest discover -s tests
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `ffmpeg is not installed` | Install it (step 1) and open a new terminal |
| Voice download fails | Your network may block huggingface.co. Download the `.onnx` and `.onnx.json` files elsewhere and put them in `voices/` |
| `A topic needs an AI model` | See step 5 |
| A web page gives little or wrong text | Copy the article into a `.txt` file and pass that |
| Port 8765 in use | `edit projects/demo --port 9000` |
| Subtitles not visible | Turn them on in your player, or upload `video.srt` with the video |

The editor has no login and listens only on your own computer. Do not expose it to a network.
Piper is licensed GPL-3.0, and each voice has its own licence. Check both before commercial use.
