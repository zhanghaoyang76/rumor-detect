from dataclasses import dataclass, field
from datetime import datetime


@dataclass(slots=True)
class CollectedItem:
    title: str
    summary: str
    platform: str
    publish_url: str
    publish_time: str = ""
    article_selector: str = "article"
    collected_at: datetime = field(default_factory=datetime.now)


@dataclass(slots=True)
class ArticleResult:
    text: str
    publish_time: str
    status: str
    message: str = ""
