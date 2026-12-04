
from pathlib import Path

import trimesh


PROJECT_ROOT = Path(__file__).resolve().parent.parent
GLB_PATH = PROJECT_ROOT / "outputs" / "polygen_final.glb"


def test_final_glb_exists():
    assert GLB_PATH.is_file(), "Final GLB file does not exist"


def test_final_glb_loads():
    scene = trimesh.load(GLB_PATH, force="scene")

    assert isinstance(scene, trimesh.Scene)
    assert len(scene.geometry) > 0


def test_final_glb_has_valid_geometry():
    scene = trimesh.load(GLB_PATH, force="scene")

    for mesh in scene.geometry.values():
        assert len(mesh.vertices) > 0
        assert len(mesh.faces) > 0
        assert mesh.is_watertight or mesh.is_winding_consistent


def test_final_glb_has_uv_coordinates():
    scene = trimesh.load(GLB_PATH, force="scene")

    for mesh in scene.geometry.values():
        assert mesh.visual.kind == "texture"
        assert mesh.visual.uv is not None
        assert len(mesh.visual.uv) == len(mesh.vertices)



def test_final_glb_has_embedded_texture():
    scene = trimesh.load(GLB_PATH, force="scene")

    for mesh in scene.geometry.values():
        material = mesh.visual.material

        assert material.baseColorTexture is not None, (
            "GLB does not contain an embedded base color texture"
        )

