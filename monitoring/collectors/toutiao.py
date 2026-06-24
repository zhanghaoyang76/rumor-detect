import json
from urllib.parse import urljoin

from monitoring.collectors.base import BaseCollector
from monitoring.schemas.monitoring import CollectedItem


class ToutiaoCollector(BaseCollector):
    source = "toutiao"
    platform = "今日头条"
    url = "https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc"

    def parse(self, content: str) -> list[CollectedItem]:
        payload = json.loads(content)
        items = []
        for row in payload.get("data", []):
            title = str(row.get("Title", "")).strip()
            if not title:
                continue
            items.append(CollectedItem(
                title=title,
                summary=str(row.get("Label", "")).strip(),
                platform=self.platform,
                publish_url=urljoin(self.url, str(row.get("Url", "")).strip()),
                article_selector="article, .article-content",
            ))
        return items
