import httpx
from datetime import datetime, timedelta

DOUBAO_API_KEY = "ark-7e08cb27-fe54-4af9-ab1f-5e47833350e6-7c91d"
DOUBAO_MODEL = "Doubao-Seed-2.1-pro-26028"
DOUBAO_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
DOUBAO_WEB_SEARCH_ENABLED = True


def _unpack_call_result(result) -> tuple[str, str]:
    if isinstance(result, tuple):
        text, error = result
        return str(text or ""), str(error or "")
    return str(result or ""), ""


def summarize_api_error(error: str) -> str:
    text = str(error or "")
    lowered = text.lower()
    if (
        "inference limit" in lowered
        and "model service has been paused" in lowered
    ):
        return (
            "豆包模型已达到推理限额，服务已暂停；"
            "请在火山方舟模型开通页面调整限额或关闭安全体验模式"
        )
    return text


def _is_retryable_error(error: str) -> bool:
    lowered = str(error or "").lower()
    if (
        "inference limit" in lowered
        or "service has been paused" in lowered
        or "http 401" in lowered
        or "http 403" in lowered
    ):
        return False
    return True


async def _call_with_retry(call, *args, **kwargs) -> tuple[str, str]:
    errors = []
    for _ in range(2):
        text, error = _unpack_call_result(await call(*args, **kwargs))
        if text:
            return text, ""
        if error:
            errors.append(error)
            if not _is_retryable_error(error):
                break
    return "", "；".join(dict.fromkeys(errors))


async def verify_official_publish(rumor_text: str) -> dict:
    start_date = (datetime.now() - timedelta(days=180)).strftime("%Y-%m-%d")
    end_date = datetime.now().strftime("%Y-%m-%d")

    system_prompt = f"""请联网搜索核查以下内容是否来自官方权威发布：{rumor_text}
限定时间：{start_date} 至 {end_date} 近六个月
限定来源：仅统计气象局、网信办、应急管理局、各级政府官网、央视、人民网、新华网等正规官方权威平台，自媒体、社交平台、个人资讯全部忽略。

判断规则：
- 只要该内容的发布主体（如某省气象台）、预警类型（如海上雷雨大风黄色预警）、核心参数（如风力等级）在官方渠道能找到相同或高度相似的发布记录，即视为"检索到相关发布记录"
- 即使具体发布时间、影响区域等细节与官方记录有出入，只要主体和类型一致，仍应判定为官方发布
- 只有在官方渠道完全找不到任何相关发布记录时，才判定为未检索到

输出严格遵守格式：
1. 若检索到相关发布记录（按上述规则判定）：
直接输出：1|发布时间:xxxx-xx-xx|平台名称:xxx|官方网址:xxx
2. 若未检索到任何官方发布记录：
只单独输出数字：0
禁止多余文字、解释、换行、表情、多余标点，严格按格式输出。"""

    # 优先使用带联网搜索的Responses API
    result_text = ""
    errors = []
    if DOUBAO_WEB_SEARCH_ENABLED:
        result_text, error = await _call_with_retry(
            _call_responses_api,
            system_prompt,
            user_content=f"请联网搜索核查：{rumor_text}",
            return_error=True,
        )
        if error:
            errors.append(summarize_api_error(error))
            if "服务已暂停" in errors[-1]:
                return {
                    "found": False,
                    "verification_error": "豆包核查失败：" + errors[-1],
                }
    if not result_text:
        result_text, error = await _call_with_retry(
            _call_chat_api,
            system_prompt,
            user_content=f"请联网搜索核查：{rumor_text}",
            return_error=True,
        )
        if error:
            errors.append(summarize_api_error(error))
    if not result_text:
        return {
            "found": False,
            "verification_error": (
                "豆包核查失败：" + "；".join(dict.fromkeys(errors))
                if errors
                else "豆包接口调用失败或未返回有效结果"
            ),
        }

    if result_text.strip().startswith("1"):
        parts = result_text.strip().split("|")
        info = {"found": True}
        for part in parts[1:]:
            if part.startswith("发布时间:"):
                info["publish_time"] = part.replace("发布时间:", "").strip()
            elif part.startswith("平台名称:"):
                info["platform"] = part.replace("平台名称:", "").strip()
            elif part.startswith("官方网址:"):
                info["url"] = part.replace("官方网址:", "").strip()
        return info
    return {"found": False}


async def get_spread_range(rumor_text: str) -> str:
    system_prompt = f"""你是专业的**气象谣言传播分析专家**，必须联网搜索以下内容在网上的传播情况。

【搜索内容】
{rumor_text}

【任务】
1. 联网搜索该内容在各大平台（微博、微信、抖音、快手、知乎、贴吧、新闻网站等）的传播情况
2. 分析传播范围、传播量级、主要传播渠道

【输出格式（必须严格遵守）】
传播范围分析：
- 主要传播平台：XXX
- 传播量级：XXX（如：少量传播/中等传播/广泛传播/病毒式传播）
- 传播特点：XXX
- 受影响人群：XXX
- 传播趋势：XXX

【约束】
- 必须联网搜索，基于真实数据
- 只输出以上格式，不要多余解释"""

    # 优先使用带联网搜索的Responses API
    if DOUBAO_WEB_SEARCH_ENABLED:
        result = await _call_responses_api(system_prompt, user_content="请搜索该谣言的传播范围")
        if result:
            return result

    return await _call_chat_api(system_prompt, user_content="请搜索该谣言的传播范围")


async def get_strategy(rumor_type: str, rumor_text: str, confidence: float = 0.0) -> str:
    if not DOUBAO_API_KEY:
        return get_default_strategy(rumor_type)

    system_prompt = f"""你是专业的**气象谣言防控专家**，必须严格按以下规则执行：

【任务】
1. 对以下气象谣言，**联网搜索最新官方防控措施、权威解读、辟谣信息**
2. 结合谣言类型、置信度，生成可执行的防控策略

【输入信息】
- 谣言内容：{rumor_text}
- 谣言类型：{rumor_type}
- 置信度：{confidence:.2%}

【输出格式（必须严格遵守，一字不差）】
谣言内容：XXX
置信度：XXX%
谣言类型：XXX
防控策略：
1. XXX（官方/权威来源）
2. XXX
3. XXX
......

【约束】
- 必须联网搜索，引用**气象局、官方媒体、权威机构**信息
- 策略具体、可执行、有针对性
- 只输出以上格式，**不要多余解释**"""

    if DOUBAO_WEB_SEARCH_ENABLED:
        result = await _call_responses_api(system_prompt)
        if result:
            return result

    result = await _call_chat_api(system_prompt)
    return result or get_default_strategy(rumor_type)


async def _call_responses_api(
    system_prompt: str,
    user_content: str = "请生成防控策略",
    return_error: bool = False,
):
    url = f"{DOUBAO_BASE_URL}/responses"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DOUBAO_API_KEY}"
    }

    payload = {
        "model": DOUBAO_MODEL,
        "input": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ],
        "temperature": 0.1,
        "tools": [
            {
                "type": "web_search",
                "max_keyword": 3,
                "sources": ["douyin", "toutiao"]
            }
        ]
    }

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(url, headers=headers, json=payload)
            try:
                result = response.json()
            except ValueError:
                result = {}

        if response.status_code == 200:
            output_list = result.get("output", [])
            text_content = ""
            for item in output_list:
                if item.get("type") == "message":
                    for content in item.get("content", []):
                        if content.get("type") == "output_text":
                            text_content += content.get("text", "")
            if text_content:
                return (text_content, "") if return_error else text_content
            # 尝试其他可能的返回结构
            if isinstance(output_list, list) and len(output_list) > 0:
                for item in output_list:
                    if isinstance(item, dict) and "content" in item:
                        for c in item["content"]:
                            if isinstance(c, dict) and "text" in c:
                                text_content += c["text"]
                        if text_content:
                            return (text_content, "") if return_error else text_content
                    if isinstance(item, dict) and "text" in item:
                        text = item["text"]
                        return (text, "") if return_error else text

        error_message = result.get("error", {}).get("message", "")
        detail = (
            f"Responses API HTTP {response.status_code}"
            + (f": {error_message}" if error_message else "")
        )
        print(f"豆包Responses API调用失败，降级到Chat API: {detail}")
        return ("", detail) if return_error else ""
    except Exception as e:
        detail = f"Responses API异常: {type(e).__name__}: {e}"
        print(f"豆包Responses API异常，降级到Chat API: {detail}")
        return ("", detail) if return_error else ""


async def _call_chat_api(
    system_prompt: str,
    user_content: str = "请生成防控策略",
    return_error: bool = False,
):
    url = f"{DOUBAO_BASE_URL}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DOUBAO_API_KEY}"
    }

    payload = {
        "model": DOUBAO_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ],
        "temperature": 0.1,
        "max_tokens": 1024
    }

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(url, headers=headers, json=payload)
            try:
                result = response.json()
            except ValueError:
                result = {}

        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        if content:
            return (content, "") if return_error else content
        error_message = result.get("error", {}).get("message", "")
        detail = (
            f"Chat API HTTP {response.status_code}"
            + (f": {error_message}" if error_message else "")
        )
        return ("", detail) if return_error else ""
    except Exception as e:
        detail = f"Chat API异常: {type(e).__name__}: {e}"
        print(f"豆包Chat API调用失败: {detail}")
        return ("", detail) if return_error else ""


def get_default_strategy(rumor_type: str) -> str:
    strategies = {
        "虚构型谣言": """谣言内容：XXX
置信度：XXX%
谣言类型：虚构型谣言
防控策略：
1. 立即通过中国气象局官方网站和新媒体平台发布权威辟谣信息
2. 联合主流媒体进行辟谣报道，扩大辟谣信息的传播范围
3. 在谣言传播的主要平台进行精准辟谣推送""",

        "夸大型谣言": """谣言内容：XXX
置信度：XXX%
谣言类型：夸大型谣言
防控策略：
1. 发布准确的气象数据和预报信息，用数据说话
2. 对比谣言描述与实际情况的差异，逐条澄清
3. 邀请气象专家进行专业解读""",

        "误导型谣言": """谣言内容：XXX
置信度：XXX%
谣言类型：误导型谣言
防控策略：
1. 针对误导性解读进行逐一纠正
2. 发布完整的原始信息和正确解读
3. 通过图文、视频等多种形式进行科普澄清""",

        "伪科学型谣言": """谣言内容：XXX
置信度：XXX%
谣言类型：伪科学型谣言
防控策略：
1. 用严谨的科学论证反驳伪科学论调
2. 邀请权威科学家进行专业点评
3. 发布通俗易懂的科学解释文章""",

        "非谣言": """该信息经识别为非谣言，属于正常的气象信息。

【建议】
1. 继续关注权威气象部门发布的最新信息
2. 做好相应的气象防护准备
3. 通过正规渠道获取后续天气变化信息"""
    }

    return strategies.get(rumor_type, strategies.get("非谣言", "暂无该类型的治理策略"))
