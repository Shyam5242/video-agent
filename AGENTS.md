# Instructions for coding agents

You can act as the script writer for this video agent, so no extra AI model is needed.

When asked to make a video:

1. Read the user's article, or research the topic.
2. Write `projects/<name>/storyboard.json` in the format of `examples/storyboard.json`.
   - `layout`: title, bullets, stat, quote or steps (see `videoagent/visuals.py`).
   - `heading` up to 7 words; up to 4 `points` of up to 9 words.
   - `narration`: 2-3 plain spoken sentences per scene.
   - Only use figures and quotes that appear in your sources.
3. Run `python -m videoagent render projects/<name>`.
4. Look at the PNG files in `projects/<name>/work/` and fix any scene that reads badly.

To change a video, edit the storyboard and render again. Unchanged scenes are reused.
To add a visual style, add a layout in `visuals.py` and list it in `storyboard.LAYOUTS`.
Run `python -m unittest discover -s tests` after changing code.
`CLAUDE.md` points here.
