import shutil
import json
import subprocess
import tempfile
from pathlib import Path

import streamlit as st
import anthropic

st.set_page_config(page_title="YouTube Master Agent", page_icon="🎬", layout="wide")
st.title("🎬 YouTube Master Agent")
st.caption("Cloud starter: Claude plans a basic edit; FFmpeg renders it.")

def ffmpeg(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or "FFmpeg failed")[-2500:])
    return p

def duration(path):
    p = ffmpeg([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ])
    return float(p.stdout.strip())

st.info("Upload only videos you own or have permission to use. This starter processes uploaded clips on the cloud server.")
with st.form("project"):
    project_name = st.text_input("Project name", "my_youtube_video")
    brief = st.text_area(
        "Video brief",
        "Make an engaging YouTube montage. Put the strongest opening moment first. Keep narration clear and avoid unnecessary gaps."
    )
    clips = st.file_uploader(
        "Upload video clips (MP4, MOV, M4V)",
        type=["mp4", "mov", "m4v"],
        accept_multiple_files=True,
        help="Starter limit: up to 5 clips, each up to 200 MB."
    )
    music = st.file_uploader("Optional background music (MP3/WAV/M4A)", type=["mp3", "wav", "m4a"])
    music_volume = st.slider("Music volume", 0.0, 0.4, 0.10, 0.01)
    subtitles = st.file_uploader("Optional subtitle file (.srt)", type=["srt"])
    submitted = st.form_submit_button("Plan and render video", type="primary")

if submitted:
    if not clips:
        st.error("Please upload at least one video clip.")
        st.stop()
    if len(clips) > 5:
        st.error("This starter supports up to 5 clips per project.")
        st.stop()
    if any(c.size > 200 * 1024 * 1024 for c in clips):
        st.error("A clip is larger than 200 MB. Please use shorter or smaller clips.")
        st.stop()
    if music and music.size > 50 * 1024 * 1024:
        st.error("Music file is larger than 50 MB.")
        st.stop()

    try:
        api_key = st.secrets["ANTHROPIC_API_KEY"]
        model = st.secrets.get("CLAUDE_MODEL", "claude-sonnet-4-5")
    except Exception:
        st.error("App owner must add ANTHROPIC_API_KEY in Streamlit app Secrets. Never paste API keys into public code.")
        st.stop()

    with st.spinner("Preparing files and asking Claude to plan the edit..."):
        work = Path(tempfile.mkdtemp(prefix="yt_cloud_"))
        try:
            paths, info = [], []
            for i, item in enumerate(clips):
                suffix = Path(item.name).suffix.lower()
                path = work / f"clip_{i:02d}{suffix}"
                path.write_bytes(item.getbuffer())
                paths.append(path)
                info.append({
                    "index": i,
                    "filename": item.name,
                    "duration_seconds": round(duration(path), 2)
                })

            client = anthropic.Anthropic(api_key=api_key)
            prompt = f"""
You are a professional YouTube video editor. Return ONLY valid JSON:
{{"clip_order":[0,1],"editing_notes":"short practical notes","title_suggestion":"short title"}}
Video brief: {brief}
Available clips: {json.dumps(info, ensure_ascii=False)}
Rules: include every clip index exactly once, do not invent clips, put the most relevant hook first.
"""
            response = client.messages.create(
                model=model,
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            raw = "".join(b.text for b in response.content if getattr(b, "type", "") == "text")
            a, b = raw.find("{"), raw.rfind("}")
            plan = json.loads(raw[a:b+1])
            order = plan["clip_order"]
            if sorted(order) != list(range(len(paths))):
                raise ValueError("Claude returned an invalid clip order. Try again.")

            st.subheader("Claude's edit plan")
            st.write(plan.get("editing_notes", ""))
            st.write("Suggested title:", plan.get("title_suggestion", ""))
            st.write("Clip order:", " → ".join(clips[i].name for i in order))

            normalized = []
            for n, idx in enumerate(order):
                out = work / f"normalized_{n:02d}.mp4"
                ffmpeg([
                    "ffmpeg", "-y", "-i", str(paths[idx]),
                    "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1",
                    "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k",
                    "-movflags", "+faststart", str(out)
                ])
                normalized.append(out)

            concat = work / "concat.txt"
            concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in normalized), encoding="utf-8")
            joined = work / "joined.mp4"
            ffmpeg(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(joined)])

            final = work / f"{Path(project_name).stem or 'youtube_video'}_final.mp4"
            if music:
                mp = work / ("music" + Path(music.name).suffix.lower())
                mp.write_bytes(music.getbuffer())
                ffmpeg([
                    "ffmpeg", "-y", "-i", str(joined), "-stream_loop", "-1", "-i", str(mp),
                    "-filter_complex", f"[1:a]volume={music_volume}[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(final)
                ])
            else:
                shutil.copyfile(joined, final)

            if subtitles:
                srt = work / "captions.srt"
                srt.write_bytes(subtitles.getbuffer())
                captioned = work / "captioned.mp4"
                ffmpeg([
                    "ffmpeg", "-y", "-i", str(final), "-i", str(srt),
                    "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text", str(captioned)
                ])
                final = captioned

            st.success("Rendering complete.")
            st.video(str(final))
            st.download_button(
                "⬇️ Download final MP4",
                data=final.read_bytes(),
                file_name=final.name,
                mime="video/mp4"
            )
            st.warning("This is a basic editor: it orders and joins clips, normalizes format, optionally mixes music, and adds selectable subtitles. It does not create new AI footage, complex transitions, animated captions, or automatic speech transcription.")
        finally:
            shutil.rmtree(work, ignore_errors=True)

st.divider()
st.caption("Security: API key is read from Streamlit Secrets. Clip filenames and durations are sent to Claude for planning; the video file contents are processed by FFmpeg on the cloud app. Cloud temporary files are deleted after processing, but do not upload private or sensitive footage.")
