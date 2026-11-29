from services.texture_application import apply_texture
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

def test_ai_texture_application():

    input_path = PROJECT_ROOT / "outputs" / "textured_model.glb"
    texture_path = PROJECT_ROOT / "outputs" / "wood_texture.png"
    output_path = PROJECT_ROOT / "outputs" / "wood_textured.glb"

    result = apply_texture(
        input_path=str(input_path),
        texture_path=str(texture_path),
        output_path=str(output_path)
    )

    assert result["message"] == "Texture applied successfully"
    assert output_path.exists()
    assert result["texture_width"] > 0
    assert result["texture_height"] > 0

    print(result)