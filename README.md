# PolyGen-AI

Turn a text prompt into an optimized, textured 3D model (`.glb`).

PolyGen-AI chains three stages: **Shap-E** generates a 3D mesh from text, **Stable Diffusion** generates a texture image, and the **PolyGen pipeline** simplifies the mesh, unwraps UVs, applies the texture and exports a single GLB file. A **FastAPI** backend exposes the pipeline, and a **Streamlit** app provides a dark, interactive UI with a built-in 3D viewer.

---

## Features

- Text prompt to downloadable `.glb` model
- Interactive 3D viewer (rotate, zoom, auto-rotate)
- Dark UI with example prompt chips, a live generation timer, result stats and a list of recent generations
- Server status badge, with the Generate button disabled when the backend is offline
- Backend address kept out of the UI (read from an environment variable or `secrets.toml`)
- One generation at a time on the GPU, with a clear "busy" response for extra requests

## How it works

```
Text prompt
   │
   ├──► Shap-E (text300M)        → raw mesh (.obj / .ply)
   ├──► Stable Diffusion 1.5     → texture image (.png)
   │
   └──► PolyGen pipeline
          1. Mesh simplification (fast-simplification)
          2. UV unwrapping (trimesh + xatlas)
          3. Texture application
          4. GLB export
          5. Validation
                │
                ▼
         polygen_final.glb
```

Shap-E and Stable Diffusion do not fit comfortably on a free-tier GPU at the same time, so the pipeline loads one model, uses it, frees GPU memory, then loads the other.

## Architecture

```
Streamlit app (your laptop)  ──HTTP──►  ngrok tunnel  ──►  FastAPI (Google Colab, GPU)
        app.py                                              POST /generate
                                                            GET  /health
```

- **Backend:** FastAPI on a GPU machine (Google Colab with an ngrok tunnel during development).
- **Frontend:** Streamlit, which sends the prompt to the API and shows the returned GLB with `<model-viewer>`.

## Project structure

```
PolyGen-AI/
├── services/
│   ├── pipeline.py            # run_pipeline(): simplify → UV → texture → GLB → validate
│   ├── uv_mapping.py          # UV unwrapping with trimesh + xatlas
│   └── ...
├── test/
│   ├── test_health.py
│   ├── test_uv_mapping.py
│   └── ...
├── api/
│   ├── asset_pipeline.py      # Shap-E + Stable Diffusion + PolyGen, end to end
│   └── routes.py              # FastAPI router: POST /generate
├── .streamlit/
│   ├── config.toml            # dark theme
│   └── secrets.toml.example   # template for the backend address
├── app.py                     # Streamlit frontend
├── test_api.py                # checks the /health endpoint
├── test_generate.py           # calls /generate and saves result.glb
└── README.md
```

*(Adjust this tree to match the files in your repository.)*

## Requirements

- **Backend:** an NVIDIA GPU with about 8 GB or more of VRAM (a Colab T4 works).
- **Frontend:** Python 3.10+ on any machine, no GPU needed.
- Python packages:
  - Backend: `torch`, `diffusers`, `transformers`, `accelerate`, `safetensors`, `trimesh`, `fast-simplification`, `xatlas`, `fastapi`, `uvicorn`, `pyngrok`, and [Shap-E](https://github.com/openai/shap-e)
  - Frontend: `streamlit`, `requests`

## Setup

### 1. Backend (Google Colab with a GPU runtime)

```bash
git clone https://github.com/openai/shap-e.git /content/shap-e
pip install -q -e /content/shap-e
pip install -q diffusers transformers accelerate safetensors trimesh fast-simplification fastapi uvicorn pyngrok
git clone https://github.com/Abhisek8895/PolyGen-AI.git /content/PolyGen-AI
```

Create the FastAPI app, attach the generator, then start the server and an ngrok tunnel:

```python
import sys, threading, uvicorn
sys.path.insert(0, "/content")
sys.path.insert(0, "/content/PolyGen-AI")

from fastapi import FastAPI
from pyngrok import ngrok
from asset_pipeline import generate_complete_asset
import routes

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

app.include_router(routes.router)
app.state.asset_generator = generate_complete_asset

ngrok.set_auth_token("YOUR_NGROK_AUTHTOKEN")   # never commit your real token
threading.Thread(
    target=lambda: uvicorn.run(app, host="0.0.0.0", port=8000),
    daemon=True,
).start()

print("API URL:", ngrok.connect(8000).public_url)
```

Copy the printed URL. It can change whenever the Colab session restarts. Run the server cell only once per session, because running it again creates a second `app` object and the tunnel may point at the old one.

### 2. Frontend (your machine)

```bash
git clone https://github.com/Abhisek8895/PolyGen-AI.git
cd PolyGen-AI
python -m venv venv
venv\Scripts\activate        # Windows (use `source venv/bin/activate` on macOS/Linux)
pip install streamlit requests
```

Tell the app where the backend is. Copy the template and edit it:

```bash
copy .streamlit\secrets.toml.example .streamlit\secrets.toml     # Windows
# cp .streamlit/secrets.toml.example .streamlit/secrets.toml     # macOS/Linux
```

Then put your backend address in `.streamlit/secrets.toml`:

```toml
POLYGEN_API_URL = "https://your-backend-address"
```

Alternatively, set the `POLYGEN_API_URL` environment variable instead of using the file.

Start the app:

```bash
streamlit run app.py
```

Open the page, check that the badge in the top right says **Server online**, enter a prompt (or click an example) and press **Generate 3D model**. Generation takes about 1 to 3 minutes.

When the backend address changes (for example after a Colab restart), update `secrets.toml` and restart Streamlit.

> `.streamlit/secrets.toml` must not be committed. Add it to `.gitignore`.

## API

### `GET /health`
Returns `{"status": "ok"}`.

### `POST /generate`
Request body:

```json
{ "prompt": "a wooden chair" }
```

- Returns the generated model as a `model/gltf-binary` file (`polygen_asset.glb`).
- Only one generation runs at a time. A request made while the GPU is busy returns `429`.
- Generation takes roughly 1 to 3 minutes, so use a long client timeout (for example 900 seconds).

| Status | Meaning |
|--------|---------|
| 200 | Success, GLB returned |
| 422 | Empty or invalid prompt |
| 429 | Another generation is in progress |
| 500 | Generation failed (check backend logs) |
| 503 | Generator not initialized |

Example:

```python
import requests

resp = requests.post(
    "https://YOUR-BACKEND-ADDRESS/generate",
    json={"prompt": "a wooden chair"},
    headers={"ngrok-skip-browser-warning": "true"},
    timeout=900,
)
open("result.glb", "wb").write(resp.content)
```

## Using the pipeline directly

```python
from asset_pipeline import generate_complete_asset

result = generate_complete_asset("a wooden chair")
print(result["final_glb"])
```

The returned dictionary contains the prompt, the mesh and texture paths, the final GLB path, vertex and face counts, and the optimization and validation results.

## Running the tests

```bash
python -m pytest test/
```

*(Or run the individual test files directly if you are not using pytest.)*

## Known issues

- **Texture colors can look wrong.** Some generated models show patchy, mismatched colors instead of the clean texture. Under investigation: the texture generation prompt and how the texture is attached to the UV-mapped mesh.
- **Mesh quality.** Shap-E meshes can have holes, thin parts and stray fragments. A mesh cleanup step (largest connected component, hole filling, smoothing) is planned.
- **Windows and xatlas.** Some `xatlas` versions crash on Windows. Version `0.0.9` has been confirmed to work, while `0.0.11` crashed on Python 3.11 with numpy 1.26.
- **Colab limits.** Sessions disconnect, the tunnel address can change on restart, and files in `/content` are lost when the session ends.
- **Speed.** Models are reloaded for every request. Keeping them loaded between requests would cut generation time noticeably.

## Roadmap

- [ ] Fix texture/UV color mismatch
- [ ] Add a mesh cleanup stage before simplification
- [ ] Keep models loaded between requests
- [ ] Job queue with real progress stages (instead of one long request)
- [ ] Show the texture image and mesh stats (vertices, faces) in the UI
- [ ] Deploy the backend on a persistent GPU service


## Author

Abhisek, [github.com/Abhisek8895](https://github.com/Abhisek8895)