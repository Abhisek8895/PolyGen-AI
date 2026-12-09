# PolyGen-AI

Turn a text prompt into an optimized, textured 3D model (`.glb`).

PolyGen-AI chains three stages: **Shap-E** generates a 3D mesh from text, **Stable Diffusion** generates a texture image, and the **PolyGen pipeline** simplifies the mesh, unwraps UVs, applies the texture and exports a single GLB file. A **FastAPI** backend exposes the pipeline, and a **Streamlit** app provides the user interface.


---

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

- **Backend:** FastAPI, running on a GPU machine (Google Colab with an ngrok tunnel during development).
- **Frontend:** Streamlit, which sends the prompt to the API and shows the returned GLB in an interactive 3D viewer (`<model-viewer>`).

## Project structure

```
PolyGen-AI/
├── services/
│   ├── pipeline.py        # run_pipeline(): simplify → UV → texture → GLB → validate
│   ├── uv_mapping.py      # UV unwrapping with trimesh + xatlas
│   └── ...
├── test/
│   ├── test_health.py
│   ├── test_uv_mapping.py
│   └── ...
├── api/
│   ├── asset_pipeline.py  # Shap-E + Stable Diffusion + PolyGen, end to end
│   └── routes.py          # FastAPI router: POST /generate
├── app.py                 # Streamlit frontend
├── test_api.py            # checks the /health endpoint
├── test_generate.py       # calls /generate and saves result.glb
└── README.md
```

*(Adjust this tree to match the files in your repository.)*

## Requirements

- **GPU backend:** an NVIDIA GPU with about 8 GB or more of VRAM (a Colab T4 works).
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

Copy the printed URL. It changes whenever the Colab session restarts.

### 2. Frontend (your machine)

```bash
git clone https://github.com/Abhisek8895/PolyGen-AI.git
cd PolyGen-AI
python -m venv venv
venv\Scripts\activate        # Windows (use `source venv/bin/activate` on macOS/Linux)
pip install streamlit requests
streamlit run app.py
```

Paste the ngrok URL into the **API URL** box in the sidebar, click **Check connection**, enter a prompt and press **Generate 3D model**.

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
    "https://YOUR-NGROK-URL/generate",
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
- **Colab limits.** Sessions disconnect, the ngrok URL changes on restart, and files in `/content` are lost when the session ends.
- **Speed.** Models are reloaded for every request. Keeping them loaded between requests would cut generation time noticeably.

## Roadmap

- [ ] Fix texture/UV color mismatch
- [ ] Add a mesh cleanup stage before simplification
- [ ] Keep models loaded between requests
- [ ] Job queue with progress status (instead of one long request)
- [ ] Show the texture image and mesh stats in the Streamlit UI
- [ ] Deploy the backend on a persistent GPU service


## Author

Abhisek, [github.com/Abhisek8895](https://github.com/Abhisek8895)
