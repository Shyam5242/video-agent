"""The storyboard is the one file that describes a video. Edit it, then re-render."""
import json
from pathlib import Path

LAYOUTS = ("title", "bullets", "stat", "quote", "steps")
THEMES = ("midnight", "paper", "forest")
ASPECTS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}


class StoryboardError(ValueError):
    pass


def validate(data):
    """Return a clean copy of the storyboard, or raise StoryboardError."""
    if not isinstance(data, dict):
        raise StoryboardError("storyboard must be a JSON object")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise StoryboardError("storyboard needs a non-empty 'scenes' list")
    theme = data.get("theme", "midnight")
    if theme not in THEMES:
        raise StoryboardError(f"theme must be one of {THEMES}")
    aspect = data.get("aspect", "16:9")
    if aspect not in ASPECTS:
        raise StoryboardError(f"aspect must be one of {tuple(ASPECTS)}")
    clean = []
    for i, s in enumerate(scenes, 1):
        if not isinstance(s, dict):
            raise StoryboardError(f"scene {i} must be an object")
        layout = s.get("layout", "bullets")
        if layout not in LAYOUTS:
            raise StoryboardError(f"scene {i}: layout must be one of {LAYOUTS}")
        narration = str(s.get("narration", "")).strip()
        if not narration:
            raise StoryboardError(f"scene {i}: 'narration' is empty")
        points = s.get("points") or []
        if not isinstance(points, list):
            raise StoryboardError(f"scene {i}: 'points' must be a list")
        clean.append({
            "layout": layout,
            "heading": str(s.get("heading", "")).strip(),
            "points": [str(p).strip() for p in points if str(p).strip()][:5],
            "narration": narration,
        })
    return {"title": str(data.get("title") or "Untitled").strip(),
            "theme": theme, "aspect": aspect, "scenes": clean}


def load(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise StoryboardError(f"{path} is not valid JSON: {e}") from e
    return validate(data)


def save(board, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(board, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)
