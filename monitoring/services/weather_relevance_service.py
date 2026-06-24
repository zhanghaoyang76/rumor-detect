WEATHER_TERMS = {
    "台风", "暴雨", "雷暴", "大风", "冰雹", "暴雪", "寒潮", "高温",
    "干旱", "洪水", "内涝", "沙尘", "降雨", "降雪", "降温", "雷电",
    "升温", "风力", "气温", "气压", "对流云团", "强对流", "龙卷风",
    "台风路径", "雾", "霜冻", "厄尔尼诺", "拉尼娜",
    "气候", "天气", "气象",
    "人工增雨", "人工降雨", "人工防雹", "人工影响天气", "气象武器",
}

CLAIM_TERMS = {
    "发布", "预警", "预报", "预计", "登陆", "生成", "增强", "减弱",
    "达到", "造成", "导致", "影响", "持续", "出现", "发生", "破坏",
    "会造成", "会导致", "将出现", "即将", "控制", "改变", "隐瞒",
    "将", "可能", "声称", "认为", "网传", "据说", "真相", "辟谣",
    "专家称", "千万别信", "马上转发",
}

EXCLUDED_TOPICS = {
    "肾损伤", "肾功能", "中暑就医", "疾病", "患者", "治疗", "医院",
    "球队", "比赛", "冠军", "明星", "演唱会", "综艺",
    "景区优惠", "酒店", "旅游攻略", "促销",
}

STRONG_WEATHER_STRUCTURES = {
    "黄色预警", "橙色预警", "红色预警", "蓝色预警", "气象台发布",
    "风力达", "降水量", "人工增雨", "人工降雨", "人工防雹",
    "人工影响天气", "气象武器", "控制天气", "控制台风",
}


def is_weather_content(text: str) -> bool:
    normalized = (text or "").strip().lower()
    has_weather = any(term in normalized for term in WEATHER_TERMS)
    has_excluded = any(term in normalized for term in EXCLUDED_TOPICS)
    has_strong_structure = any(
        term in normalized for term in STRONG_WEATHER_STRUCTURES
    )
    return has_weather and (not has_excluded or has_strong_structure)


def is_weather_claim(text: str) -> bool:
    normalized = (text or "").strip().lower()
    has_claim = any(term in normalized for term in CLAIM_TERMS)
    return is_weather_content(normalized) and has_claim
