from urllib.parse import urlsplit
from prefill.adapters.base import Portal
from prefill.adapters.greenhouse import Greenhouse
from prefill.adapters.lever import Lever


def portal(url: str) -> Portal:
    parts = urlsplit(url)
    for adapter in (Greenhouse(), Lever()):
        if (parts.scheme == "https" and parts.netloc in adapter.hosts
                and len(parts.path.strip("/").split("/")) >= 2):
            return adapter
    raise ValueError("Expected a direct HTTPS Greenhouse or Lever job URL")
