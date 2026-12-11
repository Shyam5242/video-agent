"""Turn the input (topic, text file or URL) into plain text."""
import re
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

MAX_CHARS = 20000


class _Text(HTMLParser):
    SKIP = {"script", "style", "nav", "header", "footer", "aside", "form", "noscript", "svg"}
    BLOCK = {"p", "h1", "h2", "h3", "li", "blockquote"}

    def __init__(self):
        super().__init__()
        self.skip, self.inside, self.buf, self.blocks = 0, 0, [], []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.BLOCK:
            self.flush()
            self.inside += 1

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag in self.BLOCK:
            self.flush()
            self.inside = max(0, self.inside - 1)

    def handle_data(self, data):
        if self.inside and not self.skip:
            self.buf.append(data)

    def flush(self):
        text = " ".join("".join(self.buf).split())
        if text:
            self.blocks.append(text)
        self.buf = []


def html_to_text(html):
    p = _Text()
    p.feed(html)
    p.flush()
    return "\n\n".join(p.blocks)


def read_source(source):
    """URL or text file -> article text."""
    if re.match(r"https?://", source):
        req = urllib.request.Request(source, headers={"User-Agent": "video-agent/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            charset = r.headers.get_content_charset() or "utf-8"
            text = html_to_text(r.read(3_000_000).decode(charset, "replace"))
    else:
        path = Path(source)
        if not path.is_file():
            raise FileNotFoundError(f"article not found: {source}")
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix.lower() in (".html", ".htm"):
            text = html_to_text(text)
    if not text.strip():
        raise ValueError(f"no readable text in {source}")
    return text[:MAX_CHARS]
