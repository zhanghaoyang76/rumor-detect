HIGH_RISK_PHRASES = (
    "震惊",
    "惊天",
    "千万别信",
    "不要相信专家",
    "官方隐瞒",
    "史上最强",
    "百年一遇",
    "末日",
    "毁灭",
    "破坏大气层",
    "长期干旱",
    "气候武器",
    "控制天气",
    "必然导致",
    "马上转发",
    "持续一个月",
    "连续一个月",
    "整整一个月",
    "史无前例",
)

CLAIM_PHRASES = (
    "会导致",
    "会造成",
    "即将发生",
    "将出现",
    "预测",
    "预言",
    "网传",
    "据说",
    "专家称",
    "真相",
    "辟谣",
    "登陆",
    "声称",
)


def risk_priority_score(title: str, summary: str = "") -> int:
    text = f"{title}\n{summary}".lower()
    high_risk_hits = sum(phrase.lower() in text for phrase in HIGH_RISK_PHRASES)
    claim_hits = sum(phrase.lower() in text for phrase in CLAIM_PHRASES)
    punctuation_bonus = 1 if "？" in text or "!" in text or "！" in text else 0
    return high_risk_hits * 10 + claim_hits * 3 + punctuation_bonus


def prioritize_items(items: list) -> list:
    return sorted(
        items,
        key=lambda item: risk_priority_score(item.title, item.summary),
        reverse=True,
    )
