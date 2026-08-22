import mimetypes
import os
from datetime import timedelta

import grpc
import xai_sdk

client = xai_sdk.Client(api_key=os.getenv("XAI_API_KEY"))

DEFAULT_MODEL = "grok-imagine-image-2.0"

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

def extension_from_mime(mime_type: str) -> str:
  # mimetypes.guess_extension("image/jpeg") -> ".jpg"
  ext = mimetypes.guess_extension(mime_type)
  return ext if ext else ""

def generate_images(
    *,
    prompt: str,
    style: str,
    aspect: str,
    count: int,
    input_images: list[tuple[bytes, str]],
) -> list[tuple[bytes, str]]:

    if count < 1:
        raise ValueError("count must be at least 1")
    if not input_images:
        raise ValueError("At least one input image is required")

    model = os.getenv("XAI_IMAGE_MODEL", DEFAULT_MODEL)
    full_prompt = _build_prompt(prompt=prompt, style=style)

    # Build parts: images
    file_ids = []

    # Upload input images to xAI
    for index, (image_bytes, mime_type) in enumerate(input_images):
        filename = f"input_{index}{extension_from_mime(mime_type)}"

        uploaded_file = client.files.upload(
            image_bytes,
            filename=filename,
            expires_after=timedelta(hours=1)
        )

        file_ids.append(uploaded_file.id)

    # Generate images
    try:
        responses = client.image.sample_batch(
            prompt=full_prompt,
            model=model,
            n=count,
            image_file_ids=file_ids,
            aspect_ratio=aspect,
            image_format="base64",
            )

        print(type(responses))
        print(responses)
        print(type(responses.images))

        # Append image result to results list
        results: list[tuple[bytes, str]] = []
        for response in enumerate(responses):
            image_bytes = response.image
    
            if not image_bytes:
                raise RuntimeError("xAI returned no image data")
    
            mime_type = "image/jpeg"
    
            results.append((image_bytes, mime_type))
    finally: 
        # Delete images
        for file_id in file_ids:
            try:
                client.files.delete(file_id)
            except grpc.RpcError as e:
                if e.code() == grpc.StatusCode.NOT_FOUND:
                    print("File doesn't exist or was already deleted")
                elif e.code() == grpc.StatusCode.PERMISSION_DENIED:
                    print("You don't have permission to delete this file")
                elif e.code() == grpc.StatusCode.UNAUTHENTICATED:
                    print("Invalid or missing API key")
                else:
                    print(f"Failed to delete xAI file: {e.code()} - {e.details()}")

    return results


