import sys
from pathlib import Path
import numpy as np
import pytest
import trimesh

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.uv_mapping import generate_uv_mapping


def create_test_meshes():
    """Create sample 3D meshes for UV mapping tests."""
    return {
        "cube": trimesh.creation.box(),
        "sphere": trimesh.creation.icosphere(subdivisions=2),
        "cylinder": trimesh.creation.cylinder(
            radius=1.0,
            height=2.0,
            sections=32
        )
    }


@pytest.mark.parametrize(
    "mesh_name",
    ["cube", "sphere", "cylinder"]
)
def test_uv_mapping_generation(mesh_name, tmp_path):
    """Test UV mapping generation for different 3D meshes."""

    mesh = create_test_meshes()[mesh_name]

    input_path = tmp_path / f"{mesh_name}.obj"
    output_path = tmp_path / f"mapped_{mesh_name}.obj"

    mesh.export(input_path)

    assert input_path.exists()

    result = generate_uv_mapping(
        str(input_path),
        str(output_path)
    )

    # Verify output file
    assert output_path.exists()

    # Verify function response
    assert result["message"] == "UV mapping generated successfully"
    assert result["output"] == str(output_path)
    assert result["vertices"] > 0
    assert result["faces"] > 0
    assert result["uv_coordinates"] > 0

    # Reload exported mesh
    mapped_mesh = trimesh.load(
        output_path,
        force="mesh",
        process=False
    )

    assert isinstance(mapped_mesh, trimesh.Trimesh)
    assert len(mapped_mesh.vertices) > 0
    assert len(mapped_mesh.faces) > 0

    # Validate UV coordinates
    uv = mapped_mesh.visual.uv

    assert uv is not None
    assert uv.shape == (len(mapped_mesh.vertices), 2)
    assert len(uv) == result["uv_coordinates"]

    # Validate finite UV values
    assert np.all(np.isfinite(uv))

    # Validate UV coordinate range
    assert np.all(uv >= -1e-5)
    assert np.all(uv <= 1.0 + 1e-5)

    # Validate face indices
    assert np.all(mapped_mesh.faces >= 0)
    assert np.all(mapped_mesh.faces < len(mapped_mesh.vertices))

    # Verify OBJ contains UV entries
    with open(output_path, "r", encoding="utf-8") as file:
        obj_content = file.readlines()

    uv_entries = [
        line for line in obj_content
        if line.startswith("vt ")
    ]

    assert len(uv_entries) > 0

    print(f"\n{mesh_name.upper()} UV MAPPING TEST PASSED")
    print("Vertices:", len(mapped_mesh.vertices))
    print("Faces:", len(mapped_mesh.faces))
    print("UV coordinates:", len(uv))
    print("UV minimum:", uv.min(axis=0))
    print("UV maximum:", uv.max(axis=0))


def test_uv_mapping_rejects_empty_mesh(tmp_path):
    """Verify that empty meshes are rejected."""

    input_path = tmp_path / "empty.obj"
    output_path = tmp_path / "empty_mapped.obj"

    empty_mesh = trimesh.Trimesh(
        vertices=np.empty((0, 3)),
        faces=np.empty((0, 3)),
        process=False
    )

    empty_mesh.export(input_path)

    with pytest.raises(
        ValueError,
        match="Unable to load valid 3D mesh|Mesh contains no geometry"
    ):
        generate_uv_mapping(
            str(input_path),
            str(output_path)
        )


def test_uv_mapping_rejects_invalid_input(tmp_path):
    """Verify that invalid mesh input is rejected."""

    input_path = tmp_path / "invalid.obj"
    output_path = tmp_path / "invalid_mapped.obj"

    input_path.write_text(
        "This is not a valid 3D mesh",
        encoding="utf-8"
    )

    with pytest.raises(ValueError):
        generate_uv_mapping(
            str(input_path),
            str(output_path)
        )
