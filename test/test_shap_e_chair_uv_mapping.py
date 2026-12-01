
from pathlib import Path

import numpy as np
import trimesh
import xatlas


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_PATH = PROJECT_ROOT / "outputs" / "generated_chair.obj"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

OBJ_OUTPUT = OUTPUT_DIR / "mapped_generated_chair.obj"
GLB_OUTPUT = OUTPUT_DIR / "mapped_generated_chair.glb"


def test_shap_e_chair_uv_mapping():

    # 1. Check input file
    assert INPUT_PATH.exists(), f"Missing input model: {INPUT_PATH}"

    # 2. Load generated chair
    mesh = trimesh.load(
        INPUT_PATH,
        force="mesh",
        process=False
    )

    vertices = np.asarray(mesh.vertices, dtype=np.float32)
    faces = np.asarray(mesh.faces, dtype=np.uint32)

    assert len(vertices) > 0
    assert len(faces) > 0

    print("\nOriginal Chair Geometry")
    print("Vertices:", len(vertices))
    print("Faces:", len(faces))

    # 3. Generate UV mapping using xatlas
    atlas = xatlas.Atlas()
    atlas.add_mesh(vertices, faces)
    atlas.generate()

    vmapping, indices, uvs = atlas[0]

    # 4. Reconstruct mapped mesh
    mapped_vertices = vertices[vmapping]
    mapped_faces = np.asarray(indices).reshape(-1, 3)

    mapped_mesh = trimesh.Trimesh(
        vertices=mapped_vertices,
        faces=mapped_faces,
        process=False
    )

    mapped_mesh.visual = trimesh.visual.TextureVisuals(
        uv=uvs
    )

    # 5. Validate UV coordinates
    uvs = np.asarray(uvs)

    assert uvs.shape == (len(mapped_vertices), 2)
    assert np.isfinite(uvs).all()
    assert np.all(uvs >= 0.0)
    assert np.all(uvs <= 1.0)

    assert len(mapped_mesh.faces) > 0

    # 6. Export mapped models
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    mapped_mesh.export(OBJ_OUTPUT)
    mapped_mesh.export(GLB_OUTPUT)

    # 7. Verify exported files
    assert OBJ_OUTPUT.exists()
    assert GLB_OUTPUT.exists()
    assert OBJ_OUTPUT.stat().st_size > 0
    assert GLB_OUTPUT.stat().st_size > 0

    print("\nUV Mapping Results")
    print("Mapped Vertices:", len(mapped_vertices))
    print("Mapped Faces:", len(mapped_faces))
    print("UV Shape:", uvs.shape)
    print("UV Minimum:", uvs.min(axis=0))
    print("UV Maximum:", uvs.max(axis=0))

    print("\nExport Results")
    print("OBJ:", OBJ_OUTPUT)
    print("GLB:", GLB_OUTPUT)

    print("\nShap-E Chair UV Mapping Test Passed!")
