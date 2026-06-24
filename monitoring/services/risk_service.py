def get_risk_level(confidence: float) -> str:
    if confidence <= 0.33:
        return "低风险"
    if confidence <= 0.66:
        return "中风险"
    return "高风险"
