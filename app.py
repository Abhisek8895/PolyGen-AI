import base64
import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="PolyGen-AI", page_icon="🪑", layout="centered")
st.title("PolyGen-AI: Text to 3D")

# The ngrok URL can change between Colab sessions, so it is an input
api_url = st.sidebar.text_input(
    "API URL",
    value="https://jujitsu-daintily-germproof.ngrok-free.dev",
).strip().rstrip("/")

HEADERS = {"ngrok-skip-browser-warning": "true"}

if st.sidebar.button("Check connection"):
    try:
        r = requests.get(f"{api_url}/health", headers=HEADERS, timeout=10)
        if r.status_code == 200:
            st.sidebar.success("API is reachable")
        else:
            st.sidebar.error(f"API returned {r.status_code}")
    except requests.RequestException as e:
        st.sidebar.error(f"Cannot reach API: {e}")

prompt = st.text_area(
    "Describe the object",
    value="a wooden chair",
    max_chars=500,
    height=100,
)

if st.button("Generate 3D model", type="primary"):
    if not prompt.strip():
        st.warning("Please enter a prompt.")
    else:
        with st.spinner("Generating... this takes 1-3 minutes. Keep this page open."):
            try:
                resp = requests.post(
                    f"{api_url}/generate",
                    json={"prompt": prompt.strip()},
                    headers=HEADERS,
                    timeout=900,
                )
                if resp.status_code == 200:
                    st.session_state["glb"] = resp.content
                    st.session_state["glb_prompt"] = prompt.strip()
                elif resp.status_code == 429:
                    st.warning("The server is busy with another generation. Try again shortly.")
                else:
                    st.error(f"Error {resp.status_code}: {resp.text}")
            except requests.RequestException as e:
                st.error(f"Request failed: {e}")

# Show the last result (it stays visible when the page reruns)
if "glb" in st.session_state:
    glb_bytes = st.session_state["glb"]
    st.success(f"Done: {st.session_state['glb_prompt']}")

    b64 = base64.b64encode(glb_bytes).decode()
    components.html(
        f"""
        <script type="module"
          src="https://ajax.googleapis.com/ajax/libs/model-viewer/3.5.0/model-viewer.min.js"></script>
        <model-viewer src="data:model/gltf-binary;base64,{b64}"
          camera-controls auto-rotate shadow-intensity="1"
          style="width:100%;height:480px;background:#f0f0f0;border-radius:8px;">
        </model-viewer>
        """,
        height=500,
    )

    st.download_button(
        "Download GLB",
        data=glb_bytes,
        file_name="polygen_asset.glb",
        mime="model/gltf-binary",
    )