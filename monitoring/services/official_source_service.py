import re
from urllib.parse import urlparse

from monitoring.config.source_catalog import OFFICIAL_DOMAINS


def _is_official(url: str) -> bool:
    host = urlparse(url).netloc.lower()
    return host in OFFICIAL_DOMAINS


def find_official_url(publish_url: str, text: str) -> str:
    if publish_url and _is_official(publish_url):
        return publish_url
    for url in re.findall(r"https?://[^\s<>\"'，。；]+", text or ""):
        if _is_official(url):
            return url
    return ""
