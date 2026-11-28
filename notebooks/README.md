# Texture Generation Notebook

## Overview

This notebook implements the AI-based texture generation component of PolyGen AI using Stable Diffusion.

It uses Google Colab with GPU acceleration to generate realistic texture images from text prompts. These generated textures will eventually be applied to UV-mapped 3D models.

## Technology Stack

- Python
- Google Colab
- PyTorch
- Stable Diffusion 1.5
- Hugging Face Diffusers
- Pillow

## What Has Been Implemented

- Configured Google Colab with GPU acceleration (Tesla T4).
- Installed the required Python dependencies.
- Loaded the Stable Diffusion 1.5 model.
- Generated a realistic wooden texture using a text prompt.
- Generated a 512 × 512 texture image.
- Saved the generated texture as a PNG file.

## Notebook Workflow

1. Initialize the Google Colab environment.
2. Check GPU availability.
3. Install required dependencies.
4. Load the Stable Diffusion model.
5. Provide a text prompt describing the desired texture.
6. Generate the texture image.
7. Display the generated image.
8. Save and download the texture as a PNG file.

## Upcoming Implementation

The next development phase will focus on:

- Generating different materials such as wood, stone, metal, and fabric.
- Improving texture quality and seamlessness.
- Connecting the generated texture images with the existing UV mapping and texture application services.
- Applying AI-generated textures to 3D models.
- Exporting the final textured models in GLB format.

## Project Integration

The generated PNG texture will be used by the existing `texture_application.py` service to apply materials to UV-mapped 3D models.

**Note:** This notebook currently handles AI texture generation independently. Integration with the main PolyGen pipeline is planned for a future development phase.