
import trimesh
import numpy as np
import xatlas


def generate_uv_mapping(input_path: str, output_path: str):

    print("Step 1: Loading mesh...", flush=True)

    try:
        mesh = trimesh.load(input_path, force="mesh")
    except Exception as exc:
        raise ValueError(
            f"Unable to load valid 3D mesh: {exc}"
        ) from exc

    print("Step 2: Validating mesh...", flush=True)

    if not isinstance(mesh, trimesh.Trimesh):
        raise ValueError("Invalid 3D mesh")

    vertices = np.asarray(mesh.vertices, dtype=np.float32)
    faces = np.asarray(mesh.faces, dtype=np.uint32)

    if len(vertices) == 0 or len(faces) == 0:
        raise ValueError("Mesh contains no geometry")

    if not np.all(np.isfinite(vertices)):
        raise ValueError("Mesh contains invalid vertex coordinates")

    # Ensure arrays are contiguous
    vertices = np.ascontiguousarray(vertices, dtype=np.float32)
    faces = np.ascontiguousarray(faces, dtype=np.uint32)

    if np.any(faces >= len(vertices)):
        raise ValueError("Mesh contains invalid face indices")

    print("Vertices shape:", vertices.shape, flush=True)
    print("Faces shape:", faces.shape, flush=True)

    print("Step 3: Starting UV parametrization...", flush=True)

    vmapping, indices, uvs = xatlas.parametrize(vertices, faces)

    print("Step 4: UV parametrization completed!", flush=True)

    # Validate generated vertex mapping
    vmapping = np.asarray(vmapping)

    if vmapping.ndim != 1 or len(vmapping) == 0:
        raise ValueError("UV mapping generated invalid vertex mapping")

    if np.any(vmapping >= len(vertices)):
        raise ValueError("UV mapping contains invalid vertex indices")

    # Validate generated faces
    mapped_faces = np.asarray(indices)

    if mapped_faces.size == 0 or mapped_faces.size % 3 != 0:
        raise ValueError("UV mapping generated invalid faces")

    mapped_faces = mapped_faces.reshape(-1, 3)

    if np.any(mapped_faces >= len(vmapping)):
        raise ValueError("UV mapping contains invalid face indices")

    # Validate UV coordinates
    uvs = np.asarray(uvs, dtype=np.float32)

    if uvs.ndim != 2 or uvs.shape[1] != 2:
        raise ValueError("Invalid UV coordinate dimensions")

    if len(uvs) == 0:
        raise ValueError("UV mapping generated no coordinates")

    if len(uvs) != len(vmapping):
        raise ValueError(
            "UV coordinate count does not match mapped vertices"
        )

    if not np.all(np.isfinite(uvs)):
        raise ValueError("UV coordinates contain invalid values")

    if np.any(uvs < 0.0) or np.any(uvs > 1.0):
        raise ValueError(
            "UV coordinates are outside the expected range [0, 1]"
        )

    # Reconstruct mesh using generated vertex mapping
    mapped_vertices = vertices[vmapping]

    print("Step 5: Reconstructing mesh...", flush=True)

    uv_mesh = trimesh.Trimesh(
        vertices=mapped_vertices,
        faces=mapped_faces,
        process=False
    )

    # Attach validated UV coordinates
    uv_mesh.visual = trimesh.visual.TextureVisuals(
        uv=uvs,
        material=trimesh.visual.material.SimpleMaterial()
    )

    print("Step 6: Exporting mesh...", flush=True)

    uv_mesh.export(
        output_path,
        include_texture=True
    )

    print("Step 7: UV mapping completed!", flush=True)

    return {
        "message": "UV mapping generated successfully",
        "output": output_path,
        "vertices": len(mapped_vertices),
        "faces": len(mapped_faces),
        "uv_coordinates": len(uvs)
    }
