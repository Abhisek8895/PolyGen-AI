
import sys
from pathlib import Path

import trimesh

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.mesh_optimization import optimize_mesh
from services.uv_mapping import generate_uv_mapping
from services.texture_application import apply_texture


def validate_file(file_path: Path, description: str):
    """Verify that a generated file exists and is not empty."""

    if not file_path.is_file():
        raise FileNotFoundError(
            f"{description} was not generated: {file_path}"
        )

    if file_path.stat().st_size == 0:
        raise ValueError(
            f"{description} is empty: {file_path}"
        )

    return {
        "path": str(file_path),
        "size_bytes": file_path.stat().st_size
    }


def validate_final_glb(file_path: Path):
    """Validate the exported GLB and its mesh geometry."""

    file_info = validate_file(file_path, "Final GLB")

    try:
        scene = trimesh.load(file_path, force="scene")

    except Exception as exc:
        raise ValueError(
            f"Failed to load final GLB: {exc}"
        ) from exc

    if not scene.geometry:
        raise ValueError("Final GLB contains no geometry.")

    mesh_count = 0

    for name, mesh in scene.geometry.items():

        if not isinstance(mesh, trimesh.Trimesh):
            continue

        if len(mesh.vertices) == 0:
            raise ValueError(f"Mesh '{name}' contains no vertices.")

        if len(mesh.faces) == 0:
            raise ValueError(f"Mesh '{name}' contains no faces.")

        if not mesh.is_watertight:
            print(
                f"Warning: Mesh '{name}' is not watertight.",
                flush=True
            )

        if not mesh.vertices.shape[1] == 3:
            raise ValueError(f"Mesh '{name}' has invalid vertex dimensions.")

        mesh_count += 1

    if mesh_count == 0:
        raise ValueError("Final GLB contains no valid triangle meshes.")

    file_info["mesh_count"] = mesh_count
    file_info["geometry_count"] = len(scene.geometry)

    return file_info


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
    4. Final GLB Validation
    """

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    input_mesh = Path(input_mesh_path)
    texture = Path(texture_path)

    if not input_mesh.is_file():
        raise FileNotFoundError(f"3D model not found: {input_mesh}")

    if not texture.is_file():
        raise FileNotFoundError(f"Texture not found: {texture}")

    if not 0 <= target_reduction < 1:
        raise ValueError(
            "target_reduction must be between 0 (inclusive) and 1 (exclusive)."
        )

    # Step 1: QEM Mesh Optimization
    print("\n[1/3] Optimizing 3D mesh...", flush=True)

    optimized_path = output_dir / "pipeline_optimized.obj"
    optimized_path.unlink(missing_ok=True)

    optimization_result = optimize_mesh(
        input_path=str(input_mesh),
        output_path=str(optimized_path),
        target_reduction=target_reduction
    )

    optimization_file = validate_file(
        optimized_path, "Optimized mesh"
    )

    print("Optimization completed and verified!", flush=True)

    # Step 2: UV Mapping
    print("\n[2/3] Generating UV mapping...", flush=True)

    uv_mapped_path = output_dir / "pipeline_uv_mapped.obj"
    uv_mapped_path.unlink(missing_ok=True)

    uv_result = generate_uv_mapping(
        input_path=str(optimized_path),
        output_path=str(uv_mapped_path)
    )

    uv_file = validate_file(
        uv_mapped_path, "UV-mapped mesh"
    )

    print("UV mapping completed and verified!", flush=True)

    # Step 3: AI Texture Application
    print("\n[3/3] Applying texture...", flush=True)

    final_output_path = output_dir / "polygen_final.glb"
    final_output_path.unlink(missing_ok=True)

    texture_result = apply_texture(
        input_path=str(uv_mapped_path),
        texture_path=str(texture),
        output_path=str(final_output_path)
    )

    print("Texture application completed!", flush=True)

    # Step 4: Final Output Validation
    print("\n[4/4] Validating final GLB...", flush=True)

    final_validation = validate_final_glb(final_output_path)

    print("Final GLB validation successful!", flush=True)

    print("\nPolyGen pipeline completed successfully!", flush=True)

    return {
        "optimization": optimization_result,
        "optimization_file": optimization_file,
        "uv_mapping": uv_result,
        "uv_file": uv_file,
        "texturing": texture_result,
        "final_validation": final_validation,
        "final_output": str(final_output_path)
    }


if __name__ == "__main__":

    result = run_pipeline(
        input_mesh_path="outputs/generated_chair.obj",
        texture_path="outputs/wood_texture.png",
        output_dir="outputs"
    )

    print("\nFinal Pipeline Results:")
    print(result)
