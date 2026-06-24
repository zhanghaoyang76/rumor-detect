import re

from bs4 import BeautifulSoup

from monitoring.services.weather_relevance_service import (
    CLAIM_TERMS,
    STRONG_WEATHER_STRUCTURES,
    WEATHER_TERMS,
)


NOISE_PHRASES = {
    "审图号",
    "历史列表",
    "卫星",
    "雷达",
    "风场",
    "测距",
    "图例",
    "首页",
    "上一页",
    "下一页",
    "登录",
    "注册",
    "下载",
    "分享",
    "版权",
}

TROPICAL_CYCLONE_LEGEND = {
    "super ty",
    "sty",
    "ty",
    "sts",
    "ts",
    "td",
    "超强台风",
    "强台风",
    "强热带风暴",
    "热带风暴",
    "热带低压",
}

INCOMPLETE_ENDINGS = (
    "受",
    "由于",
    "因为",
    "随着",
    "根据",
    "预计",
    "影响",
    "导致",
    "造成",
)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def is_navigation_noise(text: str) -> bool:
    normalized = _normalize(text).lower()
    if not normalized:
        return True
    noise_hits = sum(phrase in normalized for phrase in NOISE_PHRASES)
    legend_hits = sum(term in normalized for term in TROPICAL_CYCLONE_LEGEND)
    short_tokens = re.findall(r"\b[A-Za-z]{1,8}\b", normalized)
    has_map_approval = bool(re.search(r"gs[（(]?\d{4}[）)]?\d+号", normalized))
    return (
        has_map_approval
        or noise_hits >= 3
        or legend_hits >= 4
        or (len(short_tokens) >= 5 and noise_hits >= 1)
    )


def is_complete_weather_statement(text: str) -> bool:
    sentence = _normalize(text)
    if not sentence or is_navigation_noise(sentence):
        return False
    chinese_count = len(re.findall(r"[\u4e00-\u9fff]", sentence))
    if chinese_count < 12:
        return False
    if sentence.endswith(("，", ",", "：", ":", "、", "-", "—")):
        return False
    if any(sentence.endswith(ending) for ending in INCOMPLETE_ENDINGS):
        return False
    has_weather = any(term in sentence for term in WEATHER_TERMS)
    has_claim = any(term in sentence for term in CLAIM_TERMS)
    has_strong = any(term in sentence for term in STRONG_WEATHER_STRUCTURES)
    has_predicate = bool(
        re.search(
            r"(会|将|可能|预计|出现|发生|达到|持续|增强|减弱|造成|"
            r"导致|影响|发布|登陆|形成|称|认为|显示)",
            sentence,
        )
    )
    return has_weather and (has_claim or has_strong or has_predicate)


def clean_article_html(html: str, selector: str = "article") -> str:
    soup = BeautifulSoup(html, "html.parser")
    for node in soup.select(
        "script, style, nav, header, footer, aside, form, button, "
        ".nav, .navbar, .menu, .breadcrumb, .footer, .header, "
        ".sidebar, .share, .advertisement, .ad, .map-legend, "
        "[class*='legend'], [class*='toolbar']"
    ):
        node.decompose()

    selectors = [
        selector,
        "article",
        ".article-content",
        ".content",
        ".detail-content",
    ]
    container = next(
        (
            soup.select_one(candidate)
            for candidate in selectors
            if candidate and soup.select_one(candidate)
        ),
        None,
    )
    if not container:
        return ""

    paragraphs = []
    for node in container.select("p"):
        paragraph = _normalize(node.get_text(" ", strip=True))
        if paragraph and not is_navigation_noise(paragraph):
            paragraphs.append(paragraph)
    return "\n".join(paragraphs).strip()
