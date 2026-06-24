import hashlib
import re


def normalize_title(title: str) -> str:
    return re.sub(r"[\W_]+", "", title.lower(), flags=re.UNICODE)


def build_fingerprint(title: str) -> str:
    normalized = normalize_title(title)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def match_keywords(title: str, summary: str, keywords: list[str]) -> list[str]:
    text = f"{title}\n{summary}".lower()
    return [keyword for keyword in keywords if keyword.lower() in text]
