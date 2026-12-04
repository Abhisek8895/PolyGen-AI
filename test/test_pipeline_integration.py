
from pathlib import Path
from unittest.mock import patch

from services.pipeline import run_pipeline


def test_complete_pipeline_execution(tmp_path):

    # Arrange: Create dummy input files
    input_mesh = tmp_path / "input.obj"
    texture = tmp_path / "texture.png"

    input_mesh.write_text("dummy mesh")
    texture.write_text("dummy texture")

    output_dir = tmp_path / "outputs"

    # Mock the three processing services
    with (
        patch("services.pipeline.optimize_mesh") as mock_optimize,
        patch("services.pipeline.generate_uv_mapping") as mock_uv,
        patch("services.pipeline.apply_texture") as mock_texture
    ):

        mock_optimize.return_value = {
            "message": "Optimization successful"
        }

        mock_uv.return_value = {
            "message": "UV mapping successful"
        }

        mock_texture.return_value = {
            "message": "Texture applied successfully"
        }

        # Act: Run the complete pipeline
        result = run_pipeline(
            input_mesh_path=str(input_mesh),
            texture_path=str(texture),
            output_dir=str(output_dir)
        )

        # Assert: All stages were executed
        mock_optimize.assert_called_once()
        mock_uv.assert_called_once()
        mock_texture.assert_called_once()

        # Verify stage-to-stage file connections
        optimized_path = output_dir / "pipeline_optimized.obj"
        uv_path = output_dir / "pipeline_uv_mapped.obj"
        final_path = output_dir / "polygen_final.glb"

        assert mock_optimize.call_args.kwargs["input_path"] == str(input_mesh)
        assert mock_optimize.call_args.kwargs["output_path"] == str(optimized_path)

        assert mock_uv.call_args.kwargs["input_path"] == str(optimized_path)
        assert mock_uv.call_args.kwargs["output_path"] == str(uv_path)

        assert mock_texture.call_args.kwargs["input_path"] == str(uv_path)
        assert mock_texture.call_args.kwargs["output_path"] == str(final_path)

        # Verify returned results
        assert "optimization" in result
        assert "uv_mapping" in result
        assert "texturing" in result
        assert result["final_output"] == str(final_path)
