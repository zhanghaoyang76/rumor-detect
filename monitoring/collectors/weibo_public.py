import asyncio
from html import unescape

import httpx
from bs4 import BeautifulSoup

from monitoring.collectors.base import CollectorError
from monitoring.config.defaults import (
    REQUEST_TIMEOUT_SECONDS,
    WEIBO_SEARCH_TERMS,
)
from monitoring.schemas.monitoring import CollectedItem


def is_access_restricted_status(status_code: int) -> bool:
    return status_code in {403, 418, 429, 432}


def is_non_json_restriction(content_type: str, text: str) -> bool:
    content_type = (content_type or "").lower()
    prefix = (text or "").lstrip()[:100].lower()
    return (
        not prefix
        or "json" not in content_type
        or prefix.startswith(("<html", "<!doctype"))
    )


class WeiboPublicCollector:
    source = "weibo_public"
    platform = "微博公开内容"
    url = "https://m.weibo.cn/api/container/getIndex"

    def __init__(self, *, max_items: int = 30, request_interval: float = 1.2):
        self.max_items = max_items
        self.request_interval = request_interval

    @staticmethod
    def _plain_text(value: str) -> str:
        return BeautifulSoup(unescape(value or ""), "html.parser").get_text(
            " ",
            strip=True,
        )

    def parse(self, payload: dict) -> list[CollectedItem]:
        if payload.get("ok") != 1:
            return []

        items = []
        seen = set()
        for card in payload.get("data", {}).get("cards", []):
            if card.get("card_type") != 9:
                continue
            post = card.get("mblog") or {}
            post_id = str(post.get("id", "")).strip()
            publish_time = str(post.get("created_at", "")).strip()
            text = self._plain_text(str(post.get("text", "")))
            if not post_id or not publish_time or not text or post_id in seen:
                continue
            seen.add(post_id)
            author = self._plain_text(
                str((post.get("user") or {}).get("screen_name", "微博用户"))
            )
            items.append(
                CollectedItem(
                    title=f"{author}：{text[:60]}",
                    summary=text,
                    platform=self.platform,
                    publish_url=f"https://m.weibo.cn/detail/{post_id}",
                    publish_time=publish_time,
                    article_selector="article, .weibo-text, .content",
                )
            )
        return items

    async def collect(self) -> list[CollectedItem]:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 "
                "Chrome/126.0 Mobile Safari/537.36"
            ),
            "Referer": "https://m.weibo.cn/",
            "Accept": "application/json, text/plain, */*",
        }
        collected = []
        seen_urls = set()
        try:
            async with httpx.AsyncClient(
                timeout=REQUEST_TIMEOUT_SECONDS,
                headers=headers,
                follow_redirects=True,
            ) as client:
                for index, keyword in enumerate(WEIBO_SEARCH_TERMS):
                    if index:
                        await asyncio.sleep(self.request_interval)
                    response = await client.get(
                        self.url,
                        params={
                            "containerid": f"100103type=1&q={keyword}",
                            "page_type": "searchall",
                            "page": 1,
                        },
                    )
                    if is_access_restricted_status(response.status_code):
                        raise CollectorError("微博公开访问受到登录或风控限制")
                    response.raise_for_status()
                    if is_non_json_restriction(
                        response.headers.get("content-type", ""),
                        response.text,
                    ):
                        raise CollectorError("微博公开访问受到登录或风控限制")
                    payload = response.json()
                    if payload.get("ok") != 1:
                        raise CollectorError("微博公开搜索当前不可用")
                    for item in self.parse(payload):
                        if item.publish_url in seen_urls:
                            continue
                        seen_urls.add(item.publish_url)
                        collected.append(item)
                    if len(collected) >= self.max_items:
                        break
        except CollectorError:
            raise
        except (httpx.HTTPError, ValueError) as exc:
            raise CollectorError(f"微博公开内容采集失败: {exc}") from exc
        return collected[: self.max_items]
