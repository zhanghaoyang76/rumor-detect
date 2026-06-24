import json

from sqlalchemy import or_

from database import Record


def record_to_dict(record: Record) -> dict:
    return {
        "id": record.id,
        "text": record.content,
        "content": record.content,
        "title": record.title,
        "summary": record.summary,
        "category": record.rumor_type,
        "confidence": record.confidence,
        "risk_level": record.risk_level,
        "all_confidences": json.loads(record.all_confidences or "{}"),
        "matched_keywords": json.loads(record.matched_keywords or "[]"),
        "record_source": record.record_source,
        "publish_platform": record.publish_platform,
        "publish_time": record.publish_time,
        "publish_url": record.publish_url,
        "data_status": record.data_status,
        "article_status": record.article_status,
        "verification_status": record.verification_status,
        "official_publish_time": record.official_publish_time,
        "official_platform": record.official_platform,
        "official_url": record.official_url,
        "verification_message": record.verification_message,
        "batch_id": record.batch_id,
        "created_at": record.created_at.isoformat() if record.created_at else "",
    }


class RecordRepository:
    def __init__(self, session):
        self.session = session

    def exists(
        self,
        publish_url: str,
        fingerprint: str,
        batch_id: str | None = None,
    ) -> bool:
        filters = [Record.content_fingerprint == fingerprint]
        if publish_url:
            filters.append(Record.publish_url == publish_url)
        query = self.session.query(Record).filter(
            Record.record_source == "network"
        )
        if batch_id is not None:
            query = query.filter(Record.batch_id == batch_id)
        return query.filter(or_(*filters)).first() is not None

    def create_network_record(
        self,
        *,
        title: str,
        summary: str,
        content: str,
        platform: str,
        publish_url: str,
        publish_time: str,
        category: str,
        confidence: float,
        risk_level: str,
        all_confidences: dict,
        matched_keywords: list[str],
        data_status: str,
        content_fingerprint: str,
        article_status: str = "",
        verification_status: str = "",
        official_publish_time: str = "",
        official_platform: str = "",
        official_url: str = "",
        verification_message: str = "",
        batch_id: str = "",
    ) -> Record:
        record = Record(
            content=content,
            is_rumor=0 if category in {"非谣言", "核查失败"} else 1,
            rumor_type=category,
            confidence=confidence,
            risk_level=risk_level,
            publish_platform=platform,
            publish_time=publish_time,
            publish_url=publish_url,
            record_source="network",
            title=title,
            summary=summary,
            all_confidences=json.dumps(all_confidences, ensure_ascii=False),
            matched_keywords=json.dumps(matched_keywords, ensure_ascii=False),
            data_status=data_status,
            content_fingerprint=content_fingerprint,
            article_status=article_status,
            verification_status=verification_status,
            official_publish_time=official_publish_time,
            official_platform=official_platform,
            official_url=official_url,
            verification_message=verification_message,
            batch_id=batch_id,
        )
        self.session.add(record)
        self.session.flush()
        return record

    def get(self, record_id: int) -> Record | None:
        return (
            self.session.query(Record)
            .filter(Record.id == record_id, Record.record_source == "network")
            .first()
        )

    def list_records(
        self,
        *,
        platform: str | None = None,
        category: str | None = None,
        keyword: str | None = None,
        data_status: str | None = None,
        batch_id: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Record], int]:
        query = self.session.query(Record).filter(Record.record_source == "network")
        if platform:
            query = query.filter(Record.publish_platform == platform)
        if category:
            query = query.filter(Record.rumor_type == category)
        if keyword:
            query = query.filter(Record.matched_keywords.like(f'%"{keyword}"%'))
        if data_status:
            query = query.filter(Record.data_status == data_status)
        if batch_id is not None:
            query = query.filter(Record.batch_id == batch_id)
        total = query.count()
        records = (
            query.order_by(Record.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return records, total

    def latest_cached(self, limit: int = 50) -> list[Record]:
        return (
            self.session.query(Record)
            .filter(Record.record_source == "network")
            .order_by(Record.created_at.desc())
            .limit(limit)
            .all()
        )
