import streamlit as st
import os
import time
from datetime import datetime
from dotenv import load_dotenv
from utils.audio_processor import process_input
from core.transcriber import transcribe_all
from core.summarizer import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions
from core.rag_engine import build_rag_chain, ask_question

load_dotenv()

# ─── Page Config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Reel — Avi Video Assistant",
    page_icon="🎛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Design tokens ──────────────────────────────────────────────────────────────
# A warm, analog "studio console" identity — mixing-desk panels, tape amber,
# phosphor-green VU meters — instead of a cool cyberpunk grid. The waveform
# is the one recurring signature: a decorative flatline at rest, a live pulse
# while the pipeline runs, and a settled "printed take" once a session exists.
STEP_ORDER = ["audio", "transcript", "title", "summary", "extract", "rag"]
WAVEFORM_HEIGHTS = [22, 40, 65, 38, 55, 78, 34, 60, 28, 50, 72, 42, 66, 20, 82,
                    46, 34, 58, 24, 70, 38, 62, 50, 30, 76, 44, 20, 64, 48, 32,
                    72, 56, 26, 52, 38, 68, 30, 60, 42, 80, 24, 54, 36, 66, 28, 58]

def waveform_html(state="idle", n=48):
    """Signature waveform strip. state: idle | active | done"""
    bars = ""
    for i in range(n):
        h = WAVEFORM_HEIGHTS[i % len(WAVEFORM_HEIGHTS)]
        style = f"height:{h}%;" if state == "done" else ""
        bars += f'<div class="wf-bar" style="{style}"></div>'
    return f'<div class="waveform wf-{state}">{bars}</div>'

# ─── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700;9..144,900&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
    --bg: #131110;
    --panel: #1b1815;
    --panel-2: #211d18;
    --panel-raised: #262019;
    --border: #3a3229;
    --accent: #ff9d42;
    --accent-strong: #ffb35c;
    --accent-2: #8fd694;
    --accent-red: #ff5c5c;
    --text: #f4eee2;
    --text-muted: #9c9086;
    --text-dim: #6f6459;
}

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background-color: var(--bg) !important;
    color: var(--text) !important;
}

.stApp { background: var(--bg) !important; }

/* Faint tape-hiss scanlines + a warm spotlight glow, instead of a grid */
.stApp::before {
    content: '';
    position: fixed; inset: 0;
    background-image: repeating-linear-gradient(
        0deg, rgba(255,157,66,0.025) 0px, rgba(255,157,66,0.025) 1px,
        transparent 1px, transparent 3px
    );
    pointer-events: none;
    z-index: 0;
}
.stApp::after {
    content: '';
    position: fixed; top: -10%; left: 50%;
    width: 60vw; height: 40vh;
    transform: translateX(-50%);
    background: radial-gradient(ellipse at center, rgba(255,157,66,0.08), transparent 70%);
    pointer-events: none;
    z-index: 0;
}

.mono { font-family: 'JetBrains Mono', monospace; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--panel) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] * { color: var(--text) !important; }

/* ── Headings ── */
h1, h2, h3, h4, h5, h6 { font-family: 'Fraunces', serif !important; color: var(--text) !important; }

/* ── Console strip label (sidebar brand) ── */
.console-brand {
    font-family: 'Fraunces', serif;
    font-size: 1.5rem;
    font-weight: 700;
    line-height: 1.15;
    color: var(--text);
    display: flex; align-items: center; gap: 0.5rem;
}
.rec-dot {
    width: 9px; height: 9px; border-radius: 50%;
    background: var(--accent-red);
    box-shadow: 0 0 8px var(--accent-red);
    animation: rec-pulse 1.6s ease-in-out infinite;
    flex-shrink: 0;
}
.console-sub {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    color: var(--text-dim);
    letter-spacing: 0.15em;
    text-transform: uppercase;
    margin-top: 0.3rem;
}

/* ── Hero ── */
.hero-wrap { position: relative; padding-top: 0.25rem; }
.hero-title {
    font-family: 'Fraunces', serif;
    font-size: clamp(2.1rem, 4.6vw, 3.4rem);
    font-weight: 700;
    line-height: 1.05;
    margin: 0;
    color: var(--text);
}
.hero-title .accent-word { color: var(--accent); font-style: italic; }
.hero-sub {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: var(--text-dim);
    letter-spacing: 0.18em;
    text-transform: uppercase;
    margin-top: 0.6rem;
}

/* ── Waveform (signature element) ── */
.waveform { display: flex; align-items: flex-end; gap: 3px; height: 34px; margin: 0.75rem 0; }
.wf-bar { flex: 1; min-width: 2px; border-radius: 2px; transform-origin: bottom; }

.wf-idle .wf-bar { height: 12%; background: var(--border); }

.wf-active .wf-bar { height: 60%; background: var(--accent); animation: wf-pulse 1.1s ease-in-out infinite; }
.wf-active .wf-bar:nth-child(5n)   { animation-delay: 0.05s; animation-duration: 0.9s; }
.wf-active .wf-bar:nth-child(5n+1) { animation-delay: 0.20s; animation-duration: 1.3s; }
.wf-active .wf-bar:nth-child(5n+2) { animation-delay: 0.35s; animation-duration: 1.0s; }
.wf-active .wf-bar:nth-child(5n+3) { animation-delay: 0.10s; animation-duration: 1.2s; }
.wf-active .wf-bar:nth-child(5n+4) { animation-delay: 0.28s; animation-duration: 0.95s; }

.wf-done .wf-bar { background: linear-gradient(180deg, var(--accent-strong), var(--accent-2)); opacity: 0.9; }

@keyframes wf-pulse { 0%, 100% { transform: scaleY(0.35); } 50% { transform: scaleY(1); } }
@keyframes rec-pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }

@media (prefers-reduced-motion: reduce) {
    .wf-active .wf-bar { animation: none; transform: scaleY(0.7); }
    .rec-dot { animation: none; }
}

/* ── Progress panel (during pipeline run) ── */
.progress-panel {
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-left: 3px solid var(--accent);
    border-radius: 10px;
    padding: 1.1rem 1.25rem;
    margin-bottom: 1rem;
}
.progress-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    letter-spacing: 0.08em;
    color: var(--accent-strong);
    text-transform: uppercase;
    margin-bottom: 0.4rem;
}

/* ── Modules (cards) ── */
.module {
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.4rem 1.5rem;
    margin-bottom: 1rem;
    position: relative;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.02);
}
.module::after {
    content: '';
    position: absolute; top: 14px; right: 16px;
    width: 6px; height: 6px; border-radius: 50%;
    background: var(--accent-2);
    box-shadow: 0 0 6px var(--accent-2);
}
.module-title {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--text-dim);
    border-bottom: 1px dashed var(--border);
    padding-bottom: 0.6rem;
    margin-bottom: 0.85rem;
    display: inline-block;
}
.module-content {
    font-family: 'Inter', sans-serif;
    font-size: 0.9rem;
    line-height: 1.7;
    color: var(--text);
    white-space: pre-wrap;
}

/* ── Badges ── */
.badge {
    display: inline-block;
    padding: 0.22rem 0.65rem;
    border-radius: 4px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.64rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
}
.badge-amber { background: rgba(255,157,66,0.14); color: var(--accent-strong); border: 1px solid rgba(255,157,66,0.3); }
.badge-green { background: rgba(143,214,148,0.12); color: var(--accent-2); border: 1px solid rgba(143,214,148,0.28); }
.badge-red   { background: rgba(255,92,92,0.12); color: var(--accent-red); border: 1px solid rgba(255,92,92,0.28); }

/* ── Inputs ── */
.stTextInput > div > div > input,
.stSelectbox > div > div,
.stFileUploader > div > div {
    background: var(--panel-raised) !important;
    border: 1px solid var(--border) !important;
    border-radius: 7px !important;
    color: var(--text) !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.85rem !important;
}
.stTextInput > div > div > input:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(255,157,66,0.22) !important;
}
label, .stTextInput label, .stSelectbox label, .stFileUploader label {
    color: var(--text-dim) !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.7rem !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
}

/* ── Buttons ── */
.stButton > button, .stDownloadButton > button {
    background: var(--panel-raised) !important;
    color: var(--text) !important;
    border: 1px solid var(--border) !important;
    border-left: 4px solid var(--accent) !important;
    border-radius: 7px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-weight: 600 !important;
    font-size: 0.78rem !important;
    letter-spacing: 0.06em !important;
    padding: 0.6rem 1.4rem !important;
    text-transform: uppercase !important;
    transition: all 0.15s !important;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 1px var(--accent), 0 6px 18px rgba(255,157,66,0.18) !important;
}
.stButton > button:active, .stDownloadButton > button:active { transform: translateY(1px) !important; }
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible { outline: 2px solid var(--accent) !important; outline-offset: 2px !important; }

.stButton > button[kind="secondary"] { border-left: 4px solid var(--accent-red) !important; }
.stButton > button[kind="secondary"]:hover { border-color: var(--accent-red) !important; box-shadow: 0 0 0 1px var(--accent-red) !important; }

/* ── Channel status meters (sidebar) ── */
.channel {
    display: flex; align-items: center; justify-content: space-between;
    padding: 0.55rem 0.8rem;
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 8px;
    margin: 0.35rem 0;
    font-size: 0.76rem;
}
.channel-label { display: flex; align-items: center; gap: 0.5rem; }
.meter { display: flex; align-items: flex-end; gap: 2px; height: 13px; }
.meter-seg { width: 4px; height: 100%; border-radius: 1px; background: var(--border); }
.meter-pending .meter-seg { background: var(--border); }
.meter-active .meter-seg.lit { background: var(--accent); animation: seg-pulse 1s ease-in-out infinite; }
.meter-active .meter-seg.lit:nth-child(2) { animation-delay: 0.15s; }
.meter-active .meter-seg.lit:nth-child(3) { animation-delay: 0.3s; }
.meter-done .meter-seg { background: var(--accent-2); }
@keyframes seg-pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }

/* ── Transcript ── */
.transcript-box {
    background: var(--panel-raised);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1.2rem;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    line-height: 1.85;
    max-height: 300px;
    overflow-y: auto;
    color: var(--text-muted);
    white-space: pre-wrap;
    word-break: break-word;
}

/* ── Session log (chat) ── */
.session-log {
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.25rem;
    max-height: 440px;
    overflow-y: auto;
    margin-bottom: 1rem;
}
.log-entry { margin-bottom: 1.1rem; display: flex; flex-direction: column; gap: 0.25rem; }
.log-meta {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.08em;
    color: var(--text-dim);
    display: flex; gap: 0.5rem; align-items: center;
}
.log-meta .who-you { color: var(--accent-strong); font-weight: 600; }
.log-meta .who-bot { color: var(--accent-2); font-weight: 600; }
.log-bubble {
    display: inline-block;
    padding: 0.65rem 1rem;
    border-radius: 8px;
    font-size: 0.87rem;
    line-height: 1.6;
    max-width: 92%;
}
.log-entry.you { align-items: flex-end; }
.log-entry.bot { align-items: flex-start; }
.bubble-you { background: rgba(255,157,66,0.1); border: 1px solid rgba(255,157,66,0.22); border-right: 3px solid var(--accent); }
.bubble-bot { background: rgba(143,214,148,0.08); border: 1px solid rgba(143,214,148,0.2); border-left: 3px solid var(--accent-2); }

hr { border: none !important; border-top: 1px dashed var(--border) !important; margin: 1.5rem 0 !important; }

.stProgress > div > div > div { background: var(--accent) !important; }
.stSpinner > div { border-top-color: var(--accent) !important; }
[data-testid="stMarkdownContainer"] p { color: var(--text) !important; }

::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent); }
</style>
""", unsafe_allow_html=True)

# ─── Session State Init ──────────────────────────────────────────────────────────
for key, default in {
    "result": None,
    "chat_history": [],
    "processing": False,
    "pipeline_done": False,
    "pipeline_steps": {},
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ─── Helpers ────────────────────────────────────────────────────────────────────
def render_channel(label: str, key: str, icon: str):
    state = st.session_state.pipeline_steps.get(key, "pending")
    lit = {"pending": 0, "active": 3, "done": 5}[state]
    meter_cls = f"meter-{state}"
    segs = "".join(
        f'<div class="meter-seg {"lit" if i < lit else ""}"></div>' for i in range(5)
    )
    st.markdown(f"""
    <div class="channel">
        <div class="channel-label">{icon} {label}</div>
        <div class="meter {meter_cls}">{segs}</div>
    </div>""", unsafe_allow_html=True)

def render_progress(placeholder, steps: dict, message: str):
    done = sum(1 for k in STEP_ORDER if steps.get(k) == "done")
    frac = done / len(STEP_ORDER)
    n = 48
    lit = int(n * frac)
    bars = "".join(
        f'<div class="wf-bar" style="height:{WAVEFORM_HEIGHTS[i % len(WAVEFORM_HEIGHTS)]}%; '
        f'background:{"linear-gradient(180deg,var(--accent-strong),var(--accent-2))" if i < lit else "var(--border)"};"></div>'
        for i in range(n)
    )
    placeholder.markdown(f"""
    <div class="progress-panel">
        <div class="progress-label"><span class="mono">● REC {done}/{len(STEP_ORDER)}</span> — {message}</div>
        <div class="waveform">{bars}</div>
    </div>""", unsafe_allow_html=True)

# ─── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="console-brand"><span class="rec-dot"></span>Reel</div>
    <div class="console-sub">Meeting Intelligence Console</div>
    """, unsafe_allow_html=True)
    st.markdown("---")

    input_mode = st.radio("Input Source Type", ["URL or Path", "File Upload"], horizontal=True, label_visibility="collapsed")

    source_path = ""
    if input_mode == "URL or Path":
        st.markdown('<span class="badge badge-amber">Source URL / Path</span>', unsafe_allow_html=True)
        source_input = st.text_input("YouTube URL or File Path", placeholder="https://youtube.com/watch?v=... or C:/path/to/file.mp4", label_visibility="collapsed")
        source_path = source_input.strip()
    else:
        st.markdown('<span class="badge badge-amber">Upload Audio/Video</span>', unsafe_allow_html=True)
        uploaded_file = st.file_uploader("Upload media file", type=["mp4", "mp3", "wav", "m4a", "webm", "ogg", "mov", "mkv"], label_visibility="collapsed")
        if uploaded_file is not None:
            os.makedirs("downloads", exist_ok=True)
            temp_path = os.path.join("downloads", uploaded_file.name)
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            source_path = temp_path
            st.caption(f"📁 Uploaded: {uploaded_file.name}")

    language = st.selectbox("Language", ["english", "hinglish"], index=0)

    run_btn = st.button("▶  Analyse", use_container_width=True)

    if st.session_state.pipeline_done:
        st.markdown("---")
        st.markdown('<span class="badge badge-green">Channel Status</span>', unsafe_allow_html=True)
        for step, icon, label in [
            ("audio",      "🎙️", "Audio Processing"),
            ("transcript", "📼", "Transcription"),
            ("title",      "🏷️", "Title Generation"),
            ("summary",    "📋", "Summarisation"),
            ("extract",    "🔍", "Extraction"),
            ("rag",        "🧠", "RAG Engine"),
        ]:
            render_channel(label, step, icon)

# ─── Main Area ──────────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="hero-wrap">
    <div class="hero-title">Avi Video <span class="accent-word">Assistant</span></div>
    <div class="hero-sub">Transcribe · Summarise · Chat with your meetings</div>
    {waveform_html("done" if st.session_state.pipeline_done else "idle")}
</div>
""", unsafe_allow_html=True)

# ── Run Pipeline ────────────────────────────────────────────────────────────────
if run_btn:
    if not source_path.strip():
        st.error("SIGNAL MISSING — enter a YouTube URL, local file path, or upload a media file.")
    else:
        st.session_state.pipeline_done = False
        st.session_state.result = None
        st.session_state.chat_history = []
        st.session_state.pipeline_steps = {}

        progress_placeholder = st.empty()

        def update_step(key, state, message=""):
            st.session_state.pipeline_steps[key] = state
            render_progress(progress_placeholder, st.session_state.pipeline_steps, message or key)

        try:
            render_progress(progress_placeholder, {}, "Initialising signal chain…")

            update_step("audio", "active", "Processing audio…")
            chunks = process_input(source_path)
            update_step("audio", "done", "Audio processed")

            update_step("transcript", "active", "Transcribing…")
            transcript = transcribe_all(chunks, language)
            update_step("transcript", "done", "Transcript ready")

            update_step("title", "active", "Naming the session…")
            title = generate_title(transcript)
            update_step("title", "done", "Title set")

            update_step("summary", "active", "Summarising…")
            summary = summarize(transcript)
            update_step("summary", "done", "Summary ready")

            update_step("extract", "active", "Pulling action items, decisions, questions…")
            action_items = extract_action_items(transcript)
            decisions = extract_key_decisions(transcript)
            questions = extract_questions(transcript)
            update_step("extract", "done", "Extraction complete")

            update_step("rag", "active", "Spinning up the RAG engine…")
            rag_chain = build_rag_chain(transcript)
            update_step("rag", "done", "Ready for questions")

            st.session_state.result = {
                "title": title,
                "transcript": transcript,
                "summary": summary,
                "action_items": action_items,
                "key_decisions": decisions,
                "open_questions": questions,
                "rag_chain": rag_chain,
            }
            st.session_state.pipeline_done = True
            time.sleep(0.6)
            progress_placeholder.empty()
            st.rerun()

        except Exception as e:
            for k in STEP_ORDER:
                if st.session_state.pipeline_steps.get(k) == "active":
                    st.session_state.pipeline_steps[k] = "pending"
            progress_placeholder.error(f"SIGNAL LOST — {e}")

# ── Results ──────────────────────────────────────────────────────────────────────
if st.session_state.result:
    r = st.session_state.result

    st.markdown(f"""
    <div class="module">
        <div class="module-title">📌 Session Title</div>
        <div style="font-family:'Fraunces',serif;font-size:1.5rem;font-weight:600;color:var(--text)">
            {r['title']}
        </div>
    </div>""", unsafe_allow_html=True)

    col1, col2 = st.columns([3, 2], gap="medium")

    with col1:
        st.markdown(f"""
        <div class="module">
            <div class="module-title">📋 Summary</div>
            <div class="module-content">{r['summary']}</div>
        </div>""", unsafe_allow_html=True)

    with col2:
        with st.expander("📼 Full Transcript", expanded=False):
            st.markdown(f'<div class="transcript-box">{r["transcript"]}</div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3, gap="medium")

    with c1:
        st.markdown(f"""
        <div class="module">
            <div class="module-title">✅ Action Items</div>
            <div class="module-content">{r['action_items']}</div>
        </div>""", unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="module">
            <div class="module-title">🔑 Key Decisions</div>
            <div class="module-content">{r['key_decisions']}</div>
        </div>""", unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="module">
            <div class="module-title">❓ Open Questions</div>
            <div class="module-content">{r['open_questions']}</div>
        </div>""", unsafe_allow_html=True)

    # ── Export notes download ─────────────────────────────────────────────────
    export_text = f"""# {r['title']}

## 📋 Summary
{r['summary']}

## ✅ Action Items
{r['action_items']}

## 🔑 Key Decisions
{r['key_decisions']}

## ❓ Open Questions
{r['open_questions']}

---
## 📼 Full Transcript
{r['transcript']}
"""
    st.download_button(
        label="📥 Download Meeting Notes (Markdown)",
        data=export_text,
        file_name=f"{r['title'][:30].replace(' ', '_')}_notes.md",
        mime="text/markdown",
    )

    st.markdown("---")

    # ── RAG Chat (session log) ───────────────────────────────────────────────
    st.markdown('<div style="font-family:\'Fraunces\',serif;font-size:1.3rem;font-weight:600;margin-bottom:1rem">💬 Chat with your Meeting</div>', unsafe_allow_html=True)

    if st.session_state.chat_history:
        log_html = '<div class="session-log">'
        for msg in st.session_state.chat_history:
            ts = msg.get("time", "")
            if msg["role"] == "user":
                log_html += f"""
                <div class="log-entry you">
                    <div class="log-meta"><span class="mono">{ts}</span><span class="who-you">YOU</span></div>
                    <div class="log-bubble bubble-you">{msg['content']}</div>
                </div>"""
            else:
                log_html += f"""
                <div class="log-entry bot">
                    <div class="log-meta"><span class="mono">{ts}</span><span class="who-bot">ASSISTANT</span></div>
                    <div class="log-bubble bubble-bot">{msg['content']}</div>
                </div>"""
        log_html += '</div>'
        st.markdown(log_html, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="module" style="text-align:center;padding:2.2rem">
            <div style="font-size:1.8rem;margin-bottom:0.5rem">🎧</div>
            <div style="color:var(--text-muted);font-size:0.85rem">Ask anything about your meeting transcript (supports Enter key)</div>
        </div>""", unsafe_allow_html=True)

    # Use a Streamlit form so pressing Enter triggers question submission
    with st.form(key="rag_chat_form", clear_on_submit=True):
        chat_col1, chat_col2 = st.columns([5, 1], gap="small")
        with chat_col1:
            user_input = st.text_input("Your question", placeholder="What were the main decisions made? (Press Enter to ask)", label_visibility="collapsed")
        with chat_col2:
            send_btn = st.form_submit_button("Send →", use_container_width=True)

        if send_btn and user_input.strip():
            with st.spinner("Thinking…"):
                answer = ask_question(r["rag_chain"], user_input.strip())
            now = datetime.now().strftime("%H:%M:%S")
            st.session_state.chat_history.append({"role": "user", "content": user_input.strip(), "time": now})
            st.session_state.chat_history.append({"role": "assistant", "content": answer, "time": now})
            st.rerun()

    if st.session_state.chat_history:
        if st.button("🗑️ Clear Chat", type="secondary"):
            st.session_state.chat_history = []
            st.rerun()

else:
    # Empty / standby state
    st.markdown(f"""
    <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;padding:4.5rem 2rem;text-align:center">
        <div style="width:min(420px, 80vw)">{waveform_html("idle")}</div>
        <div style="font-family:'JetBrains Mono',monospace;font-size:0.7rem;letter-spacing:0.2em;color:var(--text-dim);text-transform:uppercase;margin:0.5rem 0 1rem">Standby</div>
        <div style="font-family:'Fraunces',serif;font-size:1.6rem;font-weight:700;color:var(--text);margin-bottom:0.5rem">
            Ready to roll
        </div>
        <div style="color:var(--text-muted);font-size:0.85rem;max-width:380px;line-height:1.7">
            Drop a YouTube URL or local file path in the console on the left, pick a language, and hit <strong>Analyse</strong> to start recording.
        </div>
        <div style="margin-top:2rem;display:flex;gap:0.6rem;flex-wrap:wrap;justify-content:center">
            <span class="badge badge-amber">Transcription</span>
            <span class="badge badge-green">Summarisation</span>
            <span class="badge badge-red">RAG Chat</span>
        </div>
    </div>""", unsafe_allow_html=True)