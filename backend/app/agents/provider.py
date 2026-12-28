import json
import urllib.request
from urllib.error import URLError

from app.core.config import get_settings


def generate_optional_summary(prompt: str) -> str | None:
    settings = get_settings()
    if settings.ai_provider.lower() != "ollama":
        return None

    payload = json.dumps(
        {
            "model": settings.ollama_model,
            "prompt": prompt,
            "stream": False,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{settings.ollama_base_url.rstrip('/')}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            body = json.loads(response.read().decode("utf-8"))
        return body.get("response")
    except (URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None
