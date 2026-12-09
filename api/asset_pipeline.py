import gc
import sys
from pathlib import Path

import torch
from diffusers import StableDiffusionPipeline
from shap_e.diffusion.gaussian_diffusion import diffusion_from_config
from shap_e.diffusion.sample import sample_latents
from shap_e.models.download import load_config, load_model
from shap_e.util.notebooks import decode_latent_mesh

sys.path.insert(0, "/content/PolyGen-AI")
from services.pipeline import run_pipeline

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
OUTPUT_DIR = "/content/outputs"


# ---------- Shap-E ----------
def load_shap_e():
    global xm, model, diffusion
    print("Loading Shap-E models...")
    xm = load_model("transmitter", device=device)
    model = load_model("text300M", device=device)
    diffusion = diffusion_from_config(load_config("diffusion"))
    print("Shap-E loaded successfully!")


def release_shap_e():
    global model, diffusion, xm
    for name in ("model", "diffusion", "xm"):
        globals().pop(name, None)
    gc.collect()
    torch.cuda.empty_cache()
    print("Shap-E resources released.")


def generate_3d_model(prompt, output_dir=OUTPUT_DIR):
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    print("Generating 3D model:", prompt)

    latents = sample_latents(
        batch_size=1,
        model=model,
        diffusion=diffusion,
        guidance_scale=15.0,
        model_kwargs=dict(texts=[prompt]),
        progress=True,
        clip_denoised=True,
        use_fp16=True,
        use_karras=True,
        karras_steps=64,
        sigma_min=1e-3,
        sigma_max=160,
        s_churn=0,
    )

    mesh = decode_latent_mesh(xm, latents[0]).tri_mesh()

    obj_path = output_dir / "generated_model.obj"
    ply_path = output_dir / "generated_model.ply"
    with open(obj_path, "w") as f:
        mesh.write_obj(f)
    with open(ply_path, "wb") as f:
        mesh.write_ply(f)

    return {
        "obj_path": str(obj_path),
        "ply_path": str(ply_path),
        "vertices": int(mesh.verts.shape[0]),
        "faces": int(mesh.faces.shape[0]),
    }


# ---------- Stable Diffusion ----------
def load_stable_diffusion():
    global pipe
    pipe = StableDiffusionPipeline.from_pretrained(
        "stable-diffusion-v1-5/stable-diffusion-v1-5",
        torch_dtype=torch.float16,
        safety_checker=None,
    )
    pipe = pipe.to("cuda")
    pipe.enable_attention_slicing()
    print("Stable Diffusion loaded successfully.")


def release_stable_diffusion():
    globals().pop("pipe", None)
    gc.collect()
    torch.cuda.empty_cache()
    print("Stable Diffusion resources released.")


def generate_texture(prompt, output_dir=OUTPUT_DIR):
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Texture prompt cannot be empty.")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    print("Generating texture:", prompt)

    image = pipe(
        prompt=prompt,
        negative_prompt=(
            "3D object, furniture, product, perspective, "
            "shadows, highlights, text, watermark, people"
        ),
        height=512,
        width=512,
        num_inference_steps=25,
        guidance_scale=7.5,
    ).images[0]

    texture_path = output_dir / "generated_texture.png"
    image.save(texture_path)
    return str(texture_path)


# ---------- Combined steps ----------
def generate_ai_assets(prompt):
    print("\n===== STEP 1: GPU MEMORY PREPARATION =====")
    if "pipe" in globals():
        release_stable_diffusion()
    if not all(name in globals() for name in ["model", "diffusion", "xm"]):
        load_shap_e()

    print("\n===== STEP 2: GENERATE 3D MODEL =====")
    try:
        model_result = generate_3d_model(prompt)
    finally:
        print("\n===== STEP 3: RELEASE SHAP-E =====")
        release_shap_e()

    print("\n===== STEP 4: LOAD STABLE DIFFUSION =====")
    load_stable_diffusion()

    print("\n===== STEP 5: GENERATE TEXTURE =====")
    texture_prompt = (
        f"High-quality realistic material texture for {prompt}, "
        "natural surface details, evenly distributed pattern, "
        "flat texture, no objects, no perspective"
    )
    texture_path = generate_texture(texture_prompt)

    return {
        "obj_path": model_result["obj_path"],
        "ply_path": model_result["ply_path"],
        "texture_path": texture_path,
        "vertices": model_result["vertices"],
        "faces": model_result["faces"],
    }


def generate_complete_asset(prompt, output_dir=OUTPUT_DIR):
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("\n===== POLYGEN GENERATION STARTED =====")
    assets = generate_ai_assets(prompt)

    print("\n===== PROCESSING 3D ASSETS =====")
    pipeline_result = run_pipeline(
        input_mesh_path=assets["obj_path"],
        texture_path=assets["texture_path"],
        output_dir=str(output_dir / "processed"),
        target_reduction=0.5,
    )

    result = {
        "prompt": prompt,
        "model_path": assets["obj_path"],
        "texture_path": assets["texture_path"],
        "final_glb": pipeline_result["final_output"],
        "vertices": assets["vertices"],
        "faces": assets["faces"],
        "optimization": pipeline_result["optimization"],
        "validation": pipeline_result["final_validation"],
    }
    print("\n===== POLYGEN GENERATION COMPLETED =====")
    print("Final GLB:", result["final_glb"])
    return result
