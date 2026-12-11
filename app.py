import re
import subprocess
import sys
import time
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
PORT = 8765

st.set_page_config(page_title="Video Agent", page_icon="🎬", layout="centered")
st.title("🎬 Video Agent")

# ---------- inputs ----------
mode = st.radio("Start from", ["Topic", "Article text", "Article URL", "Article file"], horizontal=True)

topic = text = url = upload = None
if mode == "Topic":
    topic = st.text_input("Topic", placeholder="How do vaccines work?")
elif mode == "Article text":
    text = st.text_area("Paste the article", height=200)
elif mode == "Article URL":
    url = st.text_input("Web page URL")
else:
    upload = st.file_uploader("Text, Markdown or HTML file", type=["txt", "md", "html", "htm"])

name = st.text_input("Project name", value="demo")

c1, c2, c3 = st.columns(3)
writer = c1.selectbox("Writer", ["auto", "ollama", "openai", "extract"],
                      help="'extract' needs no AI model but works on articles only.")
scenes = c2.slider("Scenes", 2, 15, 6)
theme = c3.selectbox("Theme", ["midnight", "paper", "forest"])
c4, c5, c6 = st.columns(3)
aspect = c4.selectbox("Aspect", ["16:9", "9:16", "1:1"])
tts = c5.selectbox("Voice", ["auto", "piper", "espeak", "silent"])
force = c6.checkbox("Overwrite storyboard", value=True)

# ---------- generate ----------
if st.button("Make video", type="primary"):
    project = "projects/" + (re.sub(r"[^A-Za-z0-9_-]", "-", name).strip("-") or "demo")
    cmd = [sys.executable, "-m", "videoagent", "make"]

    if mode == "Topic":
        if not topic or not topic.strip():
            st.error("Enter a topic.")
            st.stop()
        cmd.append(topic.strip())
    else:
        if mode == "Article text":
            if not text or not text.strip():
                st.error("Paste some text.")
                st.stop()
            src = ROOT / "projects" / "_input.txt"
            src.parent.mkdir(exist_ok=True)
            src.write_text(text, encoding="utf-8")
        elif mode == "Article URL":
            if not url or not url.strip():
                st.error("Enter a URL.")
                st.stop()
            src = url.strip()
        else:
            if upload is None:
                st.error("Choose a file.")
                st.stop()
            src = ROOT / "projects" / ("_input" + Path(upload.name).suffix)
            src.parent.mkdir(exist_ok=True)
            src.write_bytes(upload.getvalue())
        cmd += ["--article", str(src)]

    cmd += ["--writer", writer, "--scenes", str(scenes), "--theme", theme,
            "--aspect", aspect, "--tts", tts, "--out", project]
    if force:
        cmd.append("--force")

    with st.spinner("Writing script, narrating and rendering... this can take a few minutes"):
        result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)

    st.session_state["project"] = project
    st.session_state["ok"] = result.returncode == 0
    st.session_state["log"] = (result.stdout or "") + (result.stderr or "")

# ---------- result ----------
if "project" in st.session_state:
    project = st.session_state["project"]
    if st.session_state["ok"]:
        st.success("Video ready")
        video = ROOT / project / "video.mp4"
        srt = ROOT / project / "video.srt"
        if video.exists():
            st.video(video.read_bytes())
            d1, d2 = st.columns(2)
            d1.download_button("Download MP4", video.read_bytes(), "video.mp4", "video/mp4")
            if srt.exists():
                d2.download_button("Download subtitles", srt.read_bytes(), "video.srt")
    else:
        st.error("Something went wrong. See the log below.")
    with st.expander("Log"):
        st.code(st.session_state["log"] or "(empty)")

    # ---------- editor ----------
    st.divider()
    if st.button("Open editor for this project"):
        old = st.session_state.get("editor")
        if old and old.poll() is None:
            old.terminate()
            old.wait()
            time.sleep(1)
        st.session_state["editor"] = subprocess.Popen(
            [sys.executable, "-m", "videoagent", "edit", project, "--port", str(PORT)],
            cwd=ROOT,
        )
        time.sleep(2)
        st.session_state["editor_open"] = True

    if st.session_state.get("editor_open"):
        st.link_button("Go to editor", f"http://127.0.0.1:{PORT}")
        st.caption("In the editor press 'Save and render', then run 'Make video' "
                   "is not needed. Refresh this page to see the new video.")