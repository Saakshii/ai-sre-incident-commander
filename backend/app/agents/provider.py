import json
import logging
import urllib.request
from urllib.error import HTTPError, URLError

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def generate_optional_summary(prompt: str) -> str | None:
    settings = get_settings()
    if settings.ai_provider.lower() != "ollama":
        return None

    payload = json.dumps(
        {
            "model": settings.ollama_model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": 0,
            "options": {"num_gpu": 0, "num_ctx": 512, "num_predict": 64},
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{settings.ollama_base_url.rstrip('/')}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=settings.ollama_timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
        return body.get("response")
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:500]
        logger.warning(
            "Ollama returned HTTP %s (%s); using rule-based investigation summary.",
            error.code,
            detail,
        )
        return None
    except (URLError, TimeoutError, json.JSONDecodeError, OSError) as error:
        logger.warning("Ollama request failed (%s); using rule-based investigation summary.", error)
        return None
