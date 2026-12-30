"""All model calls go through this module."""
import base64
import time
from pathlib import Path

from google import genai

from .config import Settings

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
RETRY_STATUS = {429, 500, 502, 503, 504}  # rate limit or a busy server
RETRY_WAITS = (20, 40)  # seconds


BAD_KEY = ("Gemini did not accept the API key. Check GEMINI_API_KEY in source/.env, "
           "then restart the app.")


class ModelError(Exception):
    """The model call failed or returned nothing."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def ask(
    settings: Settings,
    prompt: str,
    image_path: Path | None = None,
    schema: dict | None = None,
) -> str:
    """Send one prompt. With a schema, the reply is JSON that follows it."""
    content = [{"type": "text", "text": prompt}]
    if image_path is not None:
        mime_type = IMAGE_TYPES.get(image_path.suffix.lower())
        if mime_type is None:
            raise ModelError(f"Unsupported image type: {image_path.name}")
        try:
            raw = image_path.read_bytes()
        except OSError as exc:
            raise ModelError(f"Cannot open {image_path.name}: {exc}") from exc
        data = base64.b64encode(raw).decode("ascii")
        content.append({"type": "image", "data": data, "mime_type": mime_type})

    request = {
        "model": settings.model_name,
        "input": content,
        "store": False,  # do not keep the interaction on the server
    }
    if schema is not None:
        request["response_format"] = {
            "type": "text",
            "mime_type": "application/json",
            "schema": schema,
        }

    for wait in (*RETRY_WAITS, None):
        try:
            client = genai.Client(api_key=settings.api_key)
            interaction = client.interactions.create(**request)
            break
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            if status in RETRY_STATUS and wait is not None:
                print(f"Model busy or rate limited ({status}). Retrying in {wait}s.")
                time.sleep(wait)
                continue
            if status == 401 or "API_KEY_INVALID" in str(exc) or "API key not valid" in str(exc):
                raise ModelError(BAD_KEY, 401) from exc  # not 400: a retry cannot help
            raise ModelError(f"{type(exc).__name__}: {exc}", status) from exc

    text = (interaction.output_text or "").strip()
    if not text:
        raise ModelError("The model returned an empty answer.")
    return text
