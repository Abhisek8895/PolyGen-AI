import base64
import os
import time
from concurrent.futures import ThreadPoolExecutor

import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="PolyGen-AI", page_icon="🧊", layout="wide")


# ---------------------------------------------------------------- config ----
def get_api_url() -> str:
    """API address comes from an environment variable or Streamlit secrets,
    never from the UI."""
    url = os.getenv("POLYGEN_API_URL", "")
    if not url:
        try:
            url = st.secrets.get("POLYGEN_API_URL", "")
        except Exception:
            url = ""
    return url.strip().rstrip("/")


API_URL = get_api_url()
HEADERS = {"ngrok-skip-browser-warning": "true"}

EXAMPLES = [
    "a wooden chair",
    "a modern sofa",
    "a vintage lamp",
    "a ceramic vase",
    "a small treasure chest",
    "a sci-fi crate",
]


@st.cache_data(ttl=20, show_spinner=False)
def api_online(url: str) -> bool:
    if not url:
        return False
    try:
        return requests.get(f"{url}/health", headers=HEADERS, timeout=6).status_code == 200
    except requests.RequestException:
        return False


# ------------------------------------------------------------------ style ---
st.markdown(
    """
<style>
#MainMenu, footer, header {visibility: hidden;}
.block-container {padding-top: 2.2rem; max-width: 1200px;}

.stApp {
    background:
        radial-gradient(1100px 500px at 12% -10%, rgba(124,92,255,.22), transparent 60%),
        radial-gradient(900px 500px at 100% 0%, rgba(0,212,255,.14), transparent 55%),
        #0b0d14;
}

.hero h1 {
    font-size: 3rem; font-weight: 800; letter-spacing: -1px; margin: 0;
    background: linear-gradient(90deg, #a78bfa 0%, #60a5fa 50%, #22d3ee 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.hero p {color: #9aa3b8; font-size: 1.05rem; margin: .4rem 0 0 0;}

.badge {
    display: inline-block; padding: 4px 12px; border-radius: 999px;
    font-size: .8rem; font-weight: 600; border: 1px solid;
}
.badge.on  {color: #34d399; border-color: rgba(52,211,153,.4); background: rgba(52,211,153,.08);}
.badge.off {color: #f87171; border-color: rgba(248,113,113,.4); background: rgba(248,113,113,.08);}

.card {
    background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.08);
    border-radius: 16px; padding: 1.2rem 1.3rem;
    backdrop-filter: blur(6px);
}
.card h4 {margin: 0 0 .6rem 0; color: #e5e7f0; font-size: 1rem; letter-spacing: .3px;}

.stat {
    background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.08);
    border-radius: 14px; padding: .8rem 1rem; text-align: center;
}
.stat .v {font-size: 1.5rem; font-weight: 700; color: #e5e7f0;}
.stat .l {font-size: .75rem; color: #8b93a7; text-transform: uppercase; letter-spacing: 1px;}

.timer {
    font-variant-numeric: tabular-nums; font-size: 2.2rem; font-weight: 700;
    color: #a78bfa; text-align: center;
}
.hint {color: #8b93a7; font-size: .85rem; text-align: center;}

.placeholder3d {
    height: 480px; border-radius: 16px; display: flex; flex-direction: column;
    align-items: center; justify-content: center; color: #6b7388;
    border: 1.5px dashed rgba(255,255,255,.14);
    background: repeating-linear-gradient(45deg, rgba(255,255,255,.015) 0 14px, transparent 14px 28px);
}
.placeholder3d .big {font-size: 3.5rem; margin-bottom: .4rem;}

/* inputs */
.stTextArea textarea {
    background: rgba(255,255,255,.05) !important; color: #e5e7f0 !important;
    border: 1px solid rgba(255,255,255,.12) !important; border-radius: 12px !important;
}
.stTextArea textarea:focus {border-color: #8b5cf6 !important; box-shadow: 0 0 0 1px #8b5cf6 !important;}

/* buttons */
.stButton > button {
    border-radius: 999px; border: 1px solid rgba(255,255,255,.14);
    background: rgba(255,255,255,.05); color: #cfd4e4; font-size: .82rem;
    transition: all .15s ease;
}
.stButton > button:hover {border-color: #8b5cf6; color: #fff; transform: translateY(-1px);}
.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #7c3aed, #2563eb); border: none; color: white;
    font-size: 1rem; font-weight: 700; padding: .65rem 1rem; border-radius: 12px;
    box-shadow: 0 8px 24px rgba(99,102,241,.35);
}
.stButton > button[kind="primary"]:hover {filter: brightness(1.1); transform: translateY(-1px);}
.stDownloadButton > button {
    border-radius: 12px; border: 1px solid rgba(255,255,255,.18);
    background: rgba(255,255,255,.06); color: #e5e7f0; font-weight: 600;
}
.stDownloadButton > button:hover {border-color: #22d3ee; color: #fff;}
</style>
""",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ state ---
st.session_state.setdefault("prompt", "a wooden chair")
st.session_state.setdefault("history", [])   # list of dicts: prompt, glb, seconds
st.session_state.setdefault("current", None)


def set_prompt(text: str):
    st.session_state.prompt = text


# ----------------------------------------------------------------- header ---
online = api_online(API_URL)
left, right = st.columns([5, 1])
with left:
    st.markdown(
        '<div class="hero"><h1>PolyGen-AI</h1>'
        "<p>Describe an object. Get an optimized, textured 3D model.</p></div>",
        unsafe_allow_html=True,
    )
with right:
    badge = (
        '<span class="badge on">● Server online</span>'
        if online
        else '<span class="badge off">● Server offline</span>'
    )
    st.markdown(f'<div style="text-align:right;padding-top:1rem">{badge}</div>', unsafe_allow_html=True)

st.write("")

if not API_URL:
    st.error(
        "The backend address is not configured. Set the `POLYGEN_API_URL` environment "
        "variable, or add it to `.streamlit/secrets.toml`."
    )
    st.stop()

# ---------------------------------------------------------------- layout ----
col_in, col_out = st.columns([2, 3], gap="large")

with col_in:
    st.markdown('<div class="card"><h4>✨ Prompt</h4></div>', unsafe_allow_html=True)
    st.text_area(
        "Describe your object",
        key="prompt",
        max_chars=500,
        height=130,
        label_visibility="collapsed",
        placeholder="e.g. a wooden chair with a tall backrest",
    )

    st.caption("Try an example")
    chip_cols = st.columns(3)
    for i, text in enumerate(EXAMPLES):
        chip_cols[i % 3].button(text, key=f"chip{i}", on_click=set_prompt, args=(text,), use_container_width=True)

    st.write("")
    generate = st.button("Generate 3D model", type="primary", use_container_width=True, disabled=not online)
    if not online:
        st.caption("The server is offline. Start the backend and refresh this page.")

    timer_slot = st.empty()
    msg_slot = st.empty()

    if st.session_state.history:
        st.write("")
        st.markdown('<div class="card"><h4>🕘 Recent</h4></div>', unsafe_allow_html=True)
        for i, item in enumerate(reversed(st.session_state.history[-5:])):
            idx = len(st.session_state.history) - 1 - i
            if st.button(f"{item['prompt']}  ·  {item['seconds']}s", key=f"hist{idx}", use_container_width=True):
                st.session_state.current = item
                st.rerun()


def request_model(prompt: str):
    return requests.post(
        f"{API_URL}/generate",
        json={"prompt": prompt},
        headers=HEADERS,
        timeout=900,
    )


# ------------------------------------------------------------- generation ---
if generate:
    prompt_text = st.session_state.prompt.strip()
    if not prompt_text:
        msg_slot.warning("Please enter a prompt.")
    else:
        start = time.time()
        error = None
        resp = None
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(request_model, prompt_text)
            while not future.done():
                elapsed = int(time.time() - start)
                timer_slot.markdown(
                    f'<div class="timer">{elapsed // 60:02d}:{elapsed % 60:02d}</div>'
                    '<div class="hint">Generating your model. This usually takes 1-3 minutes.<br>'
                    "Keep this page open.</div>",
                    unsafe_allow_html=True,
                )
                time.sleep(0.5)
            try:
                resp = future.result()
            except requests.RequestException as exc:
                error = f"Request failed: {exc}"

        timer_slot.empty()
        seconds = int(time.time() - start)

        if error:
            msg_slot.error(error)
        elif resp.status_code == 200:
            item = {"prompt": prompt_text, "glb": resp.content, "seconds": seconds}
            st.session_state.history.append(item)
            st.session_state.current = item
            st.rerun()
        elif resp.status_code == 429:
            msg_slot.warning("The server is busy with another generation. Try again shortly.")
        else:
            msg_slot.error(f"Generation failed (error {resp.status_code}). Check the backend logs.")

# ------------------------------------------------------------------ viewer --
with col_out:
    item = st.session_state.current
    if item is None:
        st.markdown(
            '<div class="placeholder3d"><div class="big">🧊</div>'
            "<div>Your 3D model will appear here</div></div>",
            unsafe_allow_html=True,
        )
    else:
        glb = item["glb"]
        b64 = base64.b64encode(glb).decode()
        components.html(
            f"""
            <script type="module"
              src="https://ajax.googleapis.com/ajax/libs/model-viewer/3.5.0/model-viewer.min.js"></script>
            <model-viewer src="data:model/gltf-binary;base64,{b64}"
              camera-controls auto-rotate auto-rotate-delay="500" touch-action="pan-y"
              shadow-intensity="1.2" exposure="1.1" environment-image="neutral"
              interaction-prompt="none"
              style="width:100%;height:480px;border-radius:16px;
                     background: radial-gradient(circle at 50% 35%, #1b2033, #0b0d14);
                     border:1px solid rgba(255,255,255,.08);">
            </model-viewer>
            """,
            height=490,
        )

        c1, c2, c3 = st.columns(3)
        c1.markdown(f'<div class="stat"><div class="v">{item["seconds"]}s</div><div class="l">Generation time</div></div>', unsafe_allow_html=True)
        c2.markdown(f'<div class="stat"><div class="v">{len(glb) / 1024:,.0f} KB</div><div class="l">File size</div></div>', unsafe_allow_html=True)
        c3.markdown('<div class="stat"><div class="v">GLB</div><div class="l">Format</div></div>', unsafe_allow_html=True)

        st.write("")
        st.download_button(
            "⬇ Download GLB",
            data=glb,
            file_name="polygen_asset.glb",
            mime="model/gltf-binary",
            use_container_width=True,
        )
        st.caption(f"Prompt: {item['prompt']}")