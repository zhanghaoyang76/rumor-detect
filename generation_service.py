def require_generated_text(value: str, label: str) -> str:
    text = (value or "").strip()
    if not text:
        raise ValueError(f"{label}生成失败：豆包未返回有效内容，请检查模型额度")
    return text
