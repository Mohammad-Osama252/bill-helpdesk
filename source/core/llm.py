"""All model calls go through this module."""
import base64
from pathlib import Path

from google import genai

from .config import Settings

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


class ModelError(Exception):
    """The model call failed or returned nothing."""


def ask(settings: Settings, prompt: str, image_path: Path | None = None) -> str:
    content = [{"type": "text", "text": prompt}]
    if image_path is not None:
        mime_type = IMAGE_TYPES.get(image_path.suffix.lower())
        if mime_type is None:
            raise ModelError(f"Unsupported image type: {image_path.name}")
        data = base64.b64encode(image_path.read_bytes()).decode("ascii")
        content.append({"type": "image", "data": data, "mime_type": mime_type})

    try:
        client = genai.Client(api_key=settings.api_key)
        interaction = client.interactions.create(
            model=settings.model_name,
            input=content,
            store=False,  # do not keep the interaction on the server
        )
    except Exception as exc:
        raise ModelError(f"{type(exc).__name__}: {exc}") from exc

    text = (interaction.output_text or "").strip()
    if not text:
        raise ModelError("The model returned an empty answer.")
    return text
