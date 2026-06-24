import json

from sqlalchemy import or_

from database import MonitorRawItem


class RawItemRepository:
    def __init__(self, session):
        self.session = session

    def exists(self, publish_url: str, fingerprint: str) -> bool:
        filters = [MonitorRawItem.content_fingerprint == fingerprint]
        if publish_url:
            filters.append(MonitorRawItem.publish_url == publish_url)
        return self.session.query(MonitorRawItem).filter(or_(*filters)).first() is not None

    def find(self, publish_url: str, fingerprint: str) -> MonitorRawItem | None:
        filters = [MonitorRawItem.content_fingerprint == fingerprint]
        if publish_url:
            filters.append(MonitorRawItem.publish_url == publish_url)
        return self.session.query(MonitorRawItem).filter(or_(*filters)).first()

    def create(
        self,
        *,
        title: str,
        summary: str,
        content: str,
        platform: str,
        publish_url: str,
        publish_time: str,
        content_fingerprint: str,
        matched_keywords: list[str],
        suspicious_score: int,
        batch_id: str = "",
    ) -> MonitorRawItem:
        row = MonitorRawItem(
            title=title,
            summary=summary,
            content=content,
            publish_platform=platform,
            publish_url=publish_url,
            publish_time=publish_time,
            content_fingerprint=content_fingerprint,
            matched_keywords=json.dumps(matched_keywords, ensure_ascii=False),
            suspicious_score=suspicious_score,
            batch_id=batch_id,
        )
        self.session.add(row)
        self.session.flush()
        return row

    def mark(self, row, *, status: str, reason: str) -> None:
        row.screening_status = status
        row.screening_reason = reason
        self.session.flush()

    def refresh(
        self,
        row,
        *,
        summary: str,
        content: str,
        publish_time: str,
        matched_keywords: list[str],
        suspicious_score: int,
        batch_id: str = "",
    ) -> None:
        row.summary = summary
        row.content = content
        row.publish_time = publish_time
        row.matched_keywords = json.dumps(matched_keywords, ensure_ascii=False)
        row.suspicious_score = suspicious_score
        row.batch_id = batch_id
        self.session.flush()

    def get(self, item_id: int) -> MonitorRawItem | None:
        return self.session.query(MonitorRawItem).filter(MonitorRawItem.id == item_id).first()

    def list_items(self, *, page: int = 1, page_size: int = 50):
        query = self.session.query(MonitorRawItem)
        total = query.count()
        items = (
            query.order_by(MonitorRawItem.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total


def raw_item_to_dict(row: MonitorRawItem) -> dict:
    return {
        "id": row.id,
        "title": row.title,
        "summary": row.summary,
        "content": row.content,
        "publish_platform": row.publish_platform,
        "publish_time": row.publish_time,
        "publish_url": row.publish_url,
        "matched_keywords": json.loads(row.matched_keywords or "[]"),
        "suspicious_score": row.suspicious_score,
        "screening_status": row.screening_status,
        "screening_reason": row.screening_reason,
        "batch_id": row.batch_id,
        "created_at": row.created_at.isoformat() if row.created_at else "",
    }
