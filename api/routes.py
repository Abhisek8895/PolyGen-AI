import threading
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

router = APIRouter()
generation_lock = threading.Lock()


class GenerationRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=500)


@router.post("/generate", response_class=FileResponse)
def generate_asset(payload: GenerationRequest, request: Request):
    prompt = payload.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=422, detail="Prompt cannot be empty.")

    generator = getattr(request.app.state, "asset_generator", None)
    if not callable(generator):
        raise HTTPException(status_code=503, detail="AI generation service is not initialized.")

    # Only one generation at a time, so models don't clash on the GPU
    if not generation_lock.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="Another generation is in progress. Try again shortly.")

    try:
        result = generator(prompt)
        glb_path = Path(result["final_glb"])
        if not glb_path.is_file():
            raise RuntimeError("Generated GLB file was not found.")
        return FileResponse(
            path=str(glb_path),
            media_type="model/gltf-binary",
            filename="polygen_asset.glb",
        )
    except Exception as exc:
        print(f"Generation failed: {exc}", flush=True)
        raise HTTPException(status_code=500, detail="Asset generation failed. Check backend logs.") from exc
    finally:
        generation_lock.release()
