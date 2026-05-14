"""Generate platform images via Google Gemini Imagen API."""

from __future__ import annotations

import base64
from datetime import datetime
from pathlib import Path

from google import genai
from google.genai import types


IMAGES_DIR = Path(__file__).parent.parent / "data" / "images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)

# imagen-3.0-generate-002 supports aspect_ratio but not explicit pixel dimensions.
# 16:9 → landscape (X), 1:1 → square (Instagram).
_ASPECT_MAP = {
    "x": "16:9",
    "instagram": "1:1",
}


def generate_image(prompt: str, platform: str, run_id: str) -> Path:
    """Generate an image and return the saved file path."""
    client = genai.Client()

    aspect = _ASPECT_MAP.get(platform, "1:1")

    response = client.models.generate_images(
        model="imagen-3.0-generate-002",
        prompt=prompt,
        config=types.GenerateImagesConfig(
            number_of_images=1,
            aspect_ratio=aspect,
            safety_filter_level="BLOCK_ONLY_HIGH",
            person_generation="ALLOW_ADULT",
        ),
    )

    image_data = response.generated_images[0].image.image_bytes
    ext = "png"
    filename = f"{run_id}_{platform}.{ext}"
    output_path = IMAGES_DIR / filename
    output_path.write_bytes(image_data)
    return output_path


def generate_all(x_prompt: str, ig_prompt: str) -> dict[str, Path]:
    """Generate images for both platforms. Returns {platform: path}."""
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    return {
        "x": generate_image(x_prompt, "x", run_id),
        "instagram": generate_image(ig_prompt, "instagram", run_id),
    }
