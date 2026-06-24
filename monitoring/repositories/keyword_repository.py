from database import MonitorKeyword


class KeywordRepository:
    def __init__(self, session):
        self.session = session

    def list_all(self) -> list[MonitorKeyword]:
        return self.session.query(MonitorKeyword).order_by(MonitorKeyword.id).all()

    def enabled_values(self) -> list[str]:
        rows = (
            self.session.query(MonitorKeyword)
            .filter(MonitorKeyword.enabled == 1)
            .order_by(MonitorKeyword.id)
            .all()
        )
        return [row.keyword for row in rows]

    def create(self, keyword: str) -> MonitorKeyword:
        value = keyword.strip()
        if not value:
            raise ValueError("关键词不能为空")
        row = MonitorKeyword(keyword=value, enabled=1)
        self.session.add(row)
        self.session.flush()
        return row

    def update(self, keyword_id: int, *, keyword: str, enabled: int) -> MonitorKeyword:
        row = self.session.query(MonitorKeyword).filter(MonitorKeyword.id == keyword_id).first()
        if not row:
            raise LookupError("关键词不存在")
        value = keyword.strip()
        if not value:
            raise ValueError("关键词不能为空")
        row.keyword = value
        row.enabled = 1 if enabled else 0
        self.session.flush()
        return row

    def delete(self, keyword_id: int) -> bool:
        row = self.session.query(MonitorKeyword).filter(MonitorKeyword.id == keyword_id).first()
        if not row:
            return False
        self.session.delete(row)
        self.session.flush()
        return True
