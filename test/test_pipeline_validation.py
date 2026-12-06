import sys
from pathlib import Path
import json
import struct

import trimesh
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.pipeline import validate_file, validate_final_glb


# --------------------------------------------------
# validate_file() tests
# --------------------------------------------------

def test_validate_file_missing(tmp_path):
    file_path = tmp_path / "missing.obj"

    with pytest.raises(FileNotFoundError):
        validate_file(file_path, "Test mesh")


def test_validate_file_empty(tmp_path):
    file_path = tmp_path / "empty.obj"
    file_path.touch()

    with pytest.raises(ValueError, match="is empty"):
        validate_file(file_path, "Test mesh")


def test_validate_file_valid(tmp_path):
    file_path = tmp_path / "valid.obj"
    file_path.write_text("test content")

    result = validate_file(file_path, "Test mesh")

    assert result["path"] == str(file_path)
    assert result["size_bytes"] > 0


# --------------------------------------------------
# validate_final_glb() tests
# --------------------------------------------------

def test_validate_final_glb_missing(tmp_path):
    file_path = tmp_path / "missing.glb"

    with pytest.raises(FileNotFoundError):
        validate_final_glb(file_path)


def test_validate_final_glb_empty(tmp_path):
    file_path = tmp_path / "empty.glb"
    file_path.touch()

    with pytest.raises(ValueError, match="is empty"):
        validate_final_glb(file_path)


def test_validate_final_glb_corrupted(tmp_path):
    file_path = tmp_path / "corrupted.glb"
    file_path.write_bytes(b"invalid glb content")

    with pytest.raises(ValueError, match="Failed to load final GLB"):
        validate_final_glb(file_path)



def test_validate_final_glb_without_geometry(tmp_path):
    file_path = tmp_path / "no_geometry.glb"

    # Create a valid GLB containing an empty scene.
    gltf_json = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": []}],
        "nodes": []
    }

    json_data = json.dumps(gltf_json).encode("utf-8")

    # GLB JSON chunks must be padded to 4-byte alignment.
    json_data += b" " * ((4 - len(json_data) % 4) % 4)

    total_length = 12 + 8 + len(json_data)

    glb_data = (
        struct.pack("<4sII", b"glTF", 2, total_length)
        + struct.pack("<I4s", len(json_data), b"JSON")
        + json_data
    )

    file_path.write_bytes(glb_data)

    with pytest.raises(ValueError, match="contains no geometry"):
        validate_final_glb(file_path)


def test_validate_final_glb_valid_mesh(tmp_path):
    file_path = tmp_path / "valid_mesh.glb"

    mesh = trimesh.creation.box()
    mesh.export(file_path)

    result = validate_final_glb(file_path)

    assert result["mesh_count"] == 1
    assert result["geometry_count"] == 1
    assert result["size_bytes"] > 0
