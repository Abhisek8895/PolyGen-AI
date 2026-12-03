
from pathlib import Path

from services.mesh_optimization import optimize_mesh
from services.uv_mapping import generate_uv_mapping
from services.texture_application import apply_texture


import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def run_pipeline(
    input_mesh_path: str,
    texture_path: str,
    output_dir: str = "outputs",
    target_reduction: float = 0.5
):
    """
    Run the complete PolyGen 3D asset processing pipeline.

    Workflow:
    1. QEM Mesh Optimization
    2. UV Mapping
    3. AI Texture Application
    """

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    input_mesh = Path(input_mesh_path)
    texture = Path(texture_path)

    if not input_mesh.is_file():
        raise FileNotFoundError(f"3D model not found: {input_mesh}")

    if not texture.is_file():
        raise FileNotFoundError(f"Texture not found: {texture}")

    # Step 1: QEM Mesh Optimization
    print("\n[1/3] Optimizing 3D mesh...", flush=True)

    optimized_path = output_dir / "pipeline_optimized.obj"

    optimization_result = optimize_mesh(
        input_path=str(input_mesh),
        output_path=str(optimized_path),
        target_reduction=target_reduction
    )

    print("Optimization completed!", flush=True)

    # Step 2: UV Mapping
    print("\n[2/3] Generating UV mapping...", flush=True)

    uv_mapped_path = output_dir / "pipeline_uv_mapped.obj"

    uv_result = generate_uv_mapping(
        input_path=str(optimized_path),
        output_path=str(uv_mapped_path)
    )

    print("UV mapping completed!", flush=True)

    # Step 3: AI Texture Application
    print("\n[3/3] Applying texture...", flush=True)

    final_output_path = output_dir / "polygen_final.glb"

    texture_result = apply_texture(
        input_path=str(uv_mapped_path),
        texture_path=str(texture),
        output_path=str(final_output_path)
    )

    print("\nPolyGen pipeline completed successfully!")

    return {
        "optimization": optimization_result,
        "uv_mapping": uv_result,
        "texturing": texture_result,
        "final_output": str(final_output_path)
    }


if __name__ == "__main__":

    result = run_pipeline(
        input_mesh_path="outputs/generated_chair.obj",
        texture_path="outputs/generated_texture.png",
        output_dir="outputs"
    )

    print("\nFinal Pipeline Results:")
    print(result)
