import json
from pathlib import Path

from monitoring.repositories.record_repository import RecordRepository, record_to_dict


class CacheService:
    def __init__(self, session):
        self.session = session

    def fallback(self, limit: int = 50) -> dict:
        cached = RecordRepository(self.session).latest_cached(limit)
        if cached:
            return {
                "data_status": "cache",
                "items": [
                    {**record_to_dict(record), "data_status": "cache"}
                    for record in cached
                ],
            }

        path = Path(__file__).parents[1] / "demo_data" / "historical_cases.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        items = [
            {
                "id": f"demo-{index}",
                "text": f"{row['title']}\n{row['summary']}",
                "content": f"{row['title']}\n{row['summary']}",
                "title": row["title"],
                "summary": row["summary"],
                "category": "待检测",
                "confidence": 0.0,
                "risk_level": "",
                "all_confidences": {},
                "matched_keywords": [],
                "record_source": "network",
                "publish_platform": row["platform"],
                "publish_time": row.get("publish_time", ""),
                "publish_url": row.get("publish_url", ""),
                "data_status": "demo",
                "created_at": "",
            }
            for index, row in enumerate(rows, start=1)
        ]
        return {"data_status": "demo", "items": items}
