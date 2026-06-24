import re

from monitoring.services.risk_priority_service import (
    CLAIM_PHRASES,
    HIGH_RISK_PHRASES,
)
from monitoring.services.weather_relevance_service import WEATHER_TERMS
from monitoring.services.content_cleaning_service import (
    is_complete_weather_statement,
    is_navigation_noise,
)


def _sentences(text: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", text or "").strip()
    if not normalized:
        return []
    return [
        sentence.strip()
        for sentence in re.findall(r"[^。！？!?；;]+[。！？!?；;]?", normalized)
        if sentence.strip() and not is_navigation_noise(sentence)
    ]


def _score(sentence: str, title: str) -> int:
    weather_hits = sum(term in sentence for term in WEATHER_TERMS)
    risk_hits = sum(term in sentence for term in HIGH_RISK_PHRASES)
    claim_hits = sum(term in sentence for term in CLAIM_PHRASES)
    title_hits = sum(
        term in sentence
        for term in WEATHER_TERMS
        if term in (title or "")
    )
    return weather_hits * 6 + risk_hits * 8 + claim_hits * 4 + title_hits * 2


def _is_context_continuation(sentence: str) -> bool:
    normalized = sentence.strip()
    if is_navigation_noise(normalized):
        return False
    chinese_count = len(re.findall(r"[\u4e00-\u9fff]", normalized))
    return (
        chinese_count >= 12
        and not normalized.endswith(("，", ",", "：", ":", "、"))
        and any(prefix in normalized for prefix in ("这种", "该现象", "上述", "文章还称"))
        and any(term in normalized for term in CLAIM_PHRASES + HIGH_RISK_PHRASES)
    )


def extract_weather_claim(
    title: str,
    text: str,
    *,
    max_sentences: int = 2,
    max_chars: int = 150,
) -> str:
    sentences = _sentences(text)
    ranked = sorted(
        enumerate(sentences),
        key=lambda pair: (_score(pair[1], title), -pair[0]),
        reverse=True,
    )
    selected_indexes = sorted(
        index
        for index, sentence in ranked[:max_sentences]
        if _score(sentence, title) > 0
        and is_complete_weather_statement(sentence)
    )
    selected = [sentences[index] for index in selected_indexes]
    if len(selected) < max_sentences and selected_indexes:
        next_index = selected_indexes[-1] + 1
        if (
            next_index < len(sentences)
            and _is_context_continuation(sentences[next_index])
        ):
            selected.append(sentences[next_index])
    if not selected:
        return ""

    excerpt = "".join(selected).strip()
    if len(excerpt) <= max_chars:
        return excerpt
    shortened = excerpt[:max_chars].rstrip("，,；; ")
    if shortened and shortened[-1] not in "。！？!?":
        shortened = shortened.rstrip("。！？!?") + "。"
    return shortened[:max_chars]
