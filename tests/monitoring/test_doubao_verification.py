import pytest

import doubao_api


@pytest.mark.asyncio
async def test_verify_official_reports_api_failure(monkeypatch):
    async def empty_response(*args, **kwargs):
        return ""

    monkeypatch.setattr(doubao_api, "_call_responses_api", empty_response)
    monkeypatch.setattr(doubao_api, "_call_chat_api", empty_response)

    result = await doubao_api.verify_official_publish("台风预警")

    assert result["found"] is False
    assert result["verification_error"]


@pytest.mark.asyncio
async def test_verify_official_zero_is_normal_not_found(monkeypatch):
    async def zero_response(*args, **kwargs):
        return "0"

    monkeypatch.setattr(doubao_api, "_call_responses_api", zero_response)

    result = await doubao_api.verify_official_publish("台风预警")

    assert result == {"found": False}


@pytest.mark.asyncio
async def test_verify_official_preserves_responses_and_chat_error_details(
    monkeypatch,
):
    async def responses_failure(*args, **kwargs):
        return "", "Responses API HTTP 429: quota exceeded"

    async def chat_failure(*args, **kwargs):
        return "", "Chat API HTTP 401: invalid authentication"

    monkeypatch.setattr(doubao_api, "_call_responses_api", responses_failure)
    monkeypatch.setattr(doubao_api, "_call_chat_api", chat_failure)

    result = await doubao_api.verify_official_publish("台风预警")

    assert "HTTP 429" in result["verification_error"]
    assert "HTTP 401" in result["verification_error"]


@pytest.mark.asyncio
async def test_verify_official_retries_transient_responses_failure(monkeypatch):
    calls = 0

    async def responses_retry(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            return "", "Responses API timeout"
        return "0"

    monkeypatch.setattr(doubao_api, "_call_responses_api", responses_retry)

    result = await doubao_api.verify_official_publish("台风预警")

    assert result == {"found": False}
    assert calls == 2


def test_summarizes_inference_limit_error_without_request_ids():
    raw = (
        "Responses API HTTP 429: Your account [123] has reached the set "
        "inference limit for the model, and the model service has been paused. "
        "Request id: abc"
    )

    message = doubao_api.summarize_api_error(raw)

    assert message == (
        "豆包模型已达到推理限额，服务已暂停；"
        "请在火山方舟模型开通页面调整限额或关闭安全体验模式"
    )
    assert "123" not in message
    assert "Request id" not in message


@pytest.mark.asyncio
async def test_strategy_uses_local_default_when_doubao_returns_empty(
    monkeypatch,
):
    async def empty_response(*args, **kwargs):
        return ""

    monkeypatch.setattr(doubao_api, "_call_responses_api", empty_response)
    monkeypatch.setattr(doubao_api, "_call_chat_api", empty_response)

    result = await doubao_api.get_strategy(
        "夸大型谣言",
        "网传暴雨会持续一个月",
        0.8,
    )

    assert "夸大型谣言" in result
    assert "防控策略" in result
