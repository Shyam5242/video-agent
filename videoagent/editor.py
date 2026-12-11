"""Local web editor for a project's storyboard. Listens on 127.0.0.1 only."""
import json
import secrets
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

from . import storyboard, visuals
from .render import render

PAGE = Path(__file__).with_name("editor.html")


def make_server(project, port, engine, voice):
    project = Path(project).resolve()
    board_path, video = project / "storyboard.json", project / "video.mp4"
    storyboard.load(board_path)  # fail early
    token, busy = secrets.token_hex(16), Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code, body, kind="application/json", extra=()):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def local(self):
            # Rejects DNS-rebinding requests from other sites.
            port_ = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{port_}", f"localhost:{port_}")

        def do_GET(self):
            if not self.local():
                return self.send(403, {"error": "forbidden"})
            path = self.path.split("?")[0]
            if path == "/":
                page = PAGE.read_text(encoding="utf-8").replace("__TOKEN__", token)
                self.send(200, page.encode(), "text/html; charset=utf-8")
            elif path == "/api/board":
                try:
                    self.send(200, storyboard.load(board_path))
                except (storyboard.StoryboardError, OSError) as e:
                    self.send(400, {"error": str(e)})
            elif path == "/video.mp4" and video.is_file():
                self.send_video()
            else:
                self.send(404, {"error": "not found"})

        def send_video(self):
            data = video.read_bytes()
            rng = self.headers.get("Range", "")
            if not rng.startswith("bytes="):
                return self.send(200, data, "video/mp4", [("Accept-Ranges", "bytes")])
            try:  # browsers need ranges to seek
                a, b = rng[6:].split(",")[0].split("-")
                start = int(a) if a else max(0, len(data) - int(b))
                end = min(int(b), len(data) - 1) if a and b else len(data) - 1
                assert 0 <= start <= end
            except (ValueError, AssertionError):
                return self.send(416, {"error": "bad range"})
            self.send(206, data[start:end + 1], "video/mp4",
                      [("Content-Range", f"bytes {start}-{end}/{len(data)}")])

        def do_POST(self):
            if not self.local() or self.headers.get("X-Token") != token:
                return self.send(403, {"error": "reload the page"})
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 1_000_000:
                    raise ValueError("request body too large or empty")
                data = json.loads(self.rfile.read(size))
                if self.path == "/api/preview":
                    board = storyboard.validate(data["board"])
                    index = int(data["index"])
                    with tempfile.TemporaryDirectory() as tmp:
                        png = Path(tmp) / "p.png"
                        visuals.draw_scene(board["scenes"][index], board, index, png)
                        return self.send(200, png.read_bytes(), "image/png")
                if self.path not in ("/api/save", "/api/render"):
                    return self.send(404, {"error": "not found"})
                board = storyboard.validate(data)
                storyboard.save(board, board_path)
                if self.path == "/api/render":
                    if not busy.acquire(blocking=False):
                        raise ValueError("a render is already running")
                    try:
                        render(board, video, engine, voice)
                    finally:
                        busy.release()
                self.send(200, {"ok": True})
            except Exception as e:  # report every failure to the page
                self.send(400, {"error": str(e)})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(project, port=8765, engine="auto", voice="en_US-lessac-medium"):
    server = make_server(project, port, engine, voice)
    print(f"Editor: http://127.0.0.1:{server.server_address[1]}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
