import ssl
from urllib.request import Request, urlopen

import certifi


def open_url(request: Request, timeout: float):
    if request.full_url.lower().startswith("https://"):
        context = ssl.create_default_context(cafile=certifi.where())
        return urlopen(request, timeout=timeout, context=context)
    return urlopen(request, timeout=timeout)
