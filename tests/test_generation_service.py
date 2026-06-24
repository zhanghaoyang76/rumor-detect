import pytest

from generation_service import require_generated_text


def test_require_generated_text_rejects_empty_generation():
    with pytest.raises(ValueError, match="传播范围生成失败"):
        require_generated_text("", "传播范围")


def test_require_generated_text_returns_non_empty_generation():
    assert require_generated_text("生成内容", "治理策略") == "生成内容"
