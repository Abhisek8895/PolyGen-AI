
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

    # Mock processing services and create expected output files
    with (
        patch("services.pipeline.optimize_mesh") as mock_optimize,
        patch("services.pipeline.generate_uv_mapping") as mock_uv,
        patch("services.pipeline.apply_texture") as mock_texture,
    ):

        def mock_optimization(*args, **kwargs):
            output_dir.mkdir(parents=True, exist_ok=True)
            output = output_dir / "pipeline_optimized.obj"
            output.write_text("optimized mesh")

            return {
                "message": "Optimization successful"
            }

        def mock_uv_mapping(*args, **kwargs):
            output = output_dir / "pipeline_uv_mapped.obj"
            output.write_text("UV mapped mesh")

            return {
                "message": "UV mapping successful"
            }

        def mock_texture_application(*args, **kwargs):
            output = output_dir / "polygen_final.glb"
            output.write_bytes(b"mock GLB output")

            return {
                "message": "Texture applied successfully"
            }

        mock_optimize.side_effect = mock_optimization
        mock_uv.side_effect = mock_uv_mapping
        mock_texture.side_effect = mock_texture_application

        # Mock final GLB validation because this is a dummy file
        with patch("services.pipeline.validate_final_glb") as mock_validation:

            mock_validation.return_value = {
                "message": "GLB validation successful"
            }

            result = run_pipeline(
                input_mesh_path=str(input_mesh),
                texture_path=str(texture),
                output_dir=str(output_dir),
            )

        # Assert: All processing stages were executed
        mock_optimize.assert_called_once()
        mock_uv.assert_called_once()
        mock_texture.assert_called_once()

        assert result is not None
        assert (output_dir / "pipeline_optimized.obj").is_file()
        assert (output_dir / "pipeline_uv_mapped.obj").is_file()
        assert (output_dir / "polygen_final.glb").is_file()
