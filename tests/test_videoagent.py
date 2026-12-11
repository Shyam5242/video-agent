import json
import shutil
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from videoagent import ingest, storyboard, writer
from videoagent.editor import make_server
from videoagent.render import render, subtitles

BOARD = {"title": "T", "scenes": [
    {"layout": "title", "heading": "Hello", "narration": "Hello there."},
    {"layout": "steps", "heading": "Two steps", "points": ["One", "Two"],
     "narration": "First one, then two."},
]}


class UnitTests(unittest.TestCase):
    def test_validate_rejects_empty_narration(self):
        with self.assertRaises(storyboard.StoryboardError):
            storyboard.validate({"scenes": [{"narration": " "}]})

    def test_extract_uses_headings(self):
        board = writer.extract(Path("examples/article.md").read_text(encoding="utf-8"))
        self.assertEqual(board["title"], "How a video agent works")
        self.assertEqual(board["scenes"][1]["heading"], "From words to a plan")
        storyboard.validate(board)

    def test_parse_reply_with_code_fence(self):
        self.assertEqual(writer.parse_reply('```json\n{"a": 1}\n```'), {"a": 1})

    def test_html_to_text_drops_scripts_and_menus(self):
        html = "<nav><p>Menu</p></nav><p>Body <b>text</b>.</p><script>x()</script>"
        self.assertEqual(ingest.html_to_text(html), "Body text.")

    def test_subtitle_timing(self):
        self.assertIn("00:00:02,000 --> ", subtitles(["a b", "c d"], [2.0, 2.0]))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class RenderTests(unittest.TestCase):
    def test_render_makes_mp4_with_matching_streams(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = render(storyboard.validate(BOARD), Path(tmp) / "video.mp4", "silent",
                         log=lambda *_: None)
            probe = json.loads(subprocess.check_output(
                ["ffprobe", "-v", "error", "-of", "json", "-show_streams", str(out)]))
            streams = {s["codec_type"]: s for s in probe["streams"]}
            self.assertEqual(set(streams), {"video", "audio", "subtitle"})
            self.assertAlmostEqual(float(streams["video"]["duration"]),
                                   float(streams["audio"]["duration"]), delta=0.1)


class EditorTests(unittest.TestCase):
    def test_save_needs_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            storyboard.save(storyboard.validate(BOARD), Path(tmp) / "storyboard.json")
            server = make_server(tmp, 0, "silent", "")
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                url = f"http://127.0.0.1:{server.server_address[1]}"
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                page = opener.open(url).read().decode()
                token = page.split('const TOKEN = "')[1].split('"')[0]
                body = json.dumps(BOARD).encode()
                with self.assertRaises(urllib.error.HTTPError):
                    opener.open(urllib.request.Request(url + "/api/save", body))
                ok = opener.open(urllib.request.Request(url + "/api/save", body,
                                                        {"X-Token": token}))
                self.assertEqual(ok.status, 200)
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
