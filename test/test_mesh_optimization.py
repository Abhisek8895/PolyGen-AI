import sys
from pathlib import Path

import trimesh
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.mesh_optimization import optimize_mesh


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_PATH = PROJECT_ROOT /"outputs" / "generated_chair.obj"
OUTPUT_PATH = PROJECT_ROOT / "outputs" / "test_optimized_chair.obj"


@pytest.fixture
def sample_mesh():
    if not INPUT_PATH.exists():
        pytest.skip("Generated chair model not found")

    return INPUT_PATH


def test_mesh_optimization(sample_mesh):
    result = optimize_mesh(
        input_path=str(sample_mesh),
        output_path=str(OUTPUT_PATH),
        target_reduction=0.5
    )

    assert OUTPUT_PATH.exists()
    assert result["original_faces"] > 0
    assert result["optimized_faces"] > 0
    assert result["optimized_faces"] <= result["original_faces"]
    assert 0 <= result["reduction_percentage"] < 100


def test_optimized_mesh_is_valid():
    if not OUTPUT_PATH.exists():
        pytest.skip("Run test_mesh_optimization first")

    mesh = trimesh.load(OUTPUT_PATH, force="mesh")

    assert isinstance(mesh, trimesh.Trimesh)
    assert len(mesh.vertices) > 0
    assert len(mesh.faces) > 0
    assert mesh.is_winding_consistent
