"""Nano Banana provider — Gemini native image generation.

Talks only to the Gemini API. No SQL, Dramatiq, or R2.
"""

from __future__ import annotations

import base64
import os

from google import genai
from google.genai import types

DEFAULT_MODEL = "gemini-3.1-flash-image"

STYLE_DIRECTIONS = {
    "studio": (
        "professional studio headshot, soft even lighting, "
        "clean neutral background"
    ),
    "executive": (
        "executive corporate portrait, polished lighting, "
        "subtle office or gradient backdrop"
    ),
    "creative": (
        "creative editorial portrait, stylish lighting, "
        "modern artistic atmosphere"
    ),
    "cinematic": (
        "cinematic portrait, dramatic lighting, shallow depth of field, "
        "film-like color grade"
    ),
}


def _get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")
    return genai.Client(api_key=api_key)


def _build_prompt(*, prompt: str, style: str) -> str:
    style_direction = STYLE_DIRECTIONS.get(style, style)
    user_prompt = (prompt or "").strip()

    parts = [
        "Transform the person in the reference photo into a professional portrait photograph.",
        "Preserve the person's identity, facial features, and likeness accurately.",
        f"Visual style: {style_direction}.",
        "Keep natural skin texture and realistic lighting.",
    ]
    if user_prompt:
        parts.append(f"Additional direction: {user_prompt}.")
    parts.append("Return only the edited portrait image.")
    return " ".join(parts)


def _extract_images(response) -> list[tuple[bytes, str]]:
    parts = getattr(response, "parts", None)
    if not parts:
        candidates = getattr(response, "candidates", None) or []
        if candidates and candidates[0].content is not None:
            parts = candidates[0].content.parts

    images: list[tuple[bytes, str]] = []
    for part in parts or []:
        inline = getattr(part, "inline_data", None)
        if inline is None or inline.data is None:
            continue

        data = inline.data
        if isinstance(data, str):
            data = base64.b64decode(data)

        mime_type = getattr(inline, "mime_type", None) or "image/png"
        images.append((data, mime_type))

    return images


def generate_images(
    *,
    prompt: str,
    style: str,
    aspect: str,
    count: int,
    input_images: list[tuple[bytes, str]],
) -> list[tuple[bytes, str]]:
    """Generate portrait images from reference photo bytes.

    Args:
        prompt: Free-text direction from the user.
        style: Portrait style key (studio, executive, creative, cinematic).
        aspect: Aspect ratio string supported by Gemini (e.g. "1:1").
        count: Number of images to generate (one API call each).
        input_images: List of (image_bytes, mime_type) reference images.

    Returns:
        List of (image_bytes, mime_type) generated images.
    """
    if count < 1:
        raise ValueError("count must be at least 1")
    if not input_images:
        raise ValueError("At least one input image is required")

    client = _get_client()
    model = os.getenv("GEMINI_IMAGE_MODEL", DEFAULT_MODEL)
    full_prompt = _build_prompt(prompt=prompt, style=style)

    # Build parts: images first, then the text prompt.
    # The Gemini image-edit API expects this order inside a single Content.
    image_parts = [
        types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        for image_bytes, mime_type in input_images
    ]
    text_part = types.Part.from_text(text=full_prompt)
    contents = [types.Content(parts=image_parts + [text_part], role="user")]

    results: list[tuple[bytes, str]] = []
    for _ in range(count):
        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
                image_config=types.ImageConfig(aspect_ratio=aspect),
            ),
        )

        images = _extract_images(response)
        if not images:
            raise RuntimeError("Nano Banana returned no image data")

        results.append(images[0])

    return results
