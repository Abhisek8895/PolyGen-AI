
from pathlib import Path
import trimesh
import fast_simplification


def optimize_mesh(
    input_path: str,
    output_path: str,
    target_reduction: float = 0.5
):
    """
    Simplify a 3D mesh using Quadric Error Metrics (QEM).

    Args:
        input_path: Path to the input 3D model.
        output_path: Path to save the optimized model.
        target_reduction: Fraction of faces to remove (0.0 to 1.0).
    """

    if not 0.0 <= target_reduction < 1.0:
        raise ValueError("target_reduction must be between 0.0 and 1.0")

    input_file = Path(input_path)
    output_file = Path(output_path)

    if not input_file.exists():
        raise FileNotFoundError(f"Input mesh not found: {input_file}")

    output_file.parent.mkdir(parents=True, exist_ok=True)

    mesh = trimesh.load(input_file, force="mesh")

    if not isinstance(mesh, trimesh.Trimesh):
        raise ValueError("Input file does not contain a valid triangular mesh")

    if len(mesh.faces) < 4:
        raise ValueError("Mesh must contain at least 4 faces")

    original_vertices = len(mesh.vertices)
    original_faces = len(mesh.faces)

    target_faces = max(
        4,
        int(original_faces * (1 - target_reduction))
    )

    vertices, faces = fast_simplification.simplify(
        mesh.vertices,
        mesh.faces,
        target_count=target_faces
    )

    optimized_mesh = trimesh.Trimesh(
        vertices=vertices,
        faces=faces,
        process=True
    )

    if len(optimized_mesh.faces) == 0:
        raise ValueError("Mesh optimization produced an empty mesh")

    optimized_mesh.export(output_file)

    optimized_vertices = len(optimized_mesh.vertices)
    optimized_faces = len(optimized_mesh.faces)

    actual_reduction = (
        (original_faces - optimized_faces) / original_faces
    ) * 100

    return {
        "input_path": str(input_file),
        "output_path": str(output_file),
        "original_vertices": original_vertices,
        "original_faces": original_faces,
        "optimized_vertices": optimized_vertices,
        "optimized_faces": optimized_faces,
        "reduction_percentage": round(actual_reduction, 2)
    }

if __name__ == "__main__":
    result = optimize_mesh(
        input_path="outputs/generated_chair.obj",
        output_path="outputs/optimized_chair.obj",
        target_reduction=0.5
    )

    print("Mesh optimization completed!")
    print(result)