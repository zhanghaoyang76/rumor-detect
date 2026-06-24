import json
from datetime import datetime

from database import MonitorSetting
from monitoring.config.defaults import DEFAULT_SOURCES


class SettingRepository:
    def __init__(self, session):
        self.session = session

    def get_or_create(self) -> MonitorSetting:
        row = self.session.query(MonitorSetting).filter(MonitorSetting.id == 1).first()
        if not row:
            row = MonitorSetting(id=1)
            self.session.add(row)
            self.session.flush()
        else:
            enabled = json.loads(row.enabled_sources or "[]")
            legacy_article_sources = {
                "toutiao_articles",
                "baijiahao_articles",
                "sohu_articles",
                "netease_articles",
            }
            if legacy_article_sources.intersection(enabled):
                enabled = [
                    source
                    for source in enabled
                    if source not in legacy_article_sources
                ]
            article_sources = [
                source for source in DEFAULT_SOURCES if source.endswith("_articles")
            ]
            missing_article_sources = [
                source for source in article_sources if source not in enabled
            ]
            if missing_article_sources:
                enabled.extend(missing_article_sources)
                row.enabled_sources = json.dumps(enabled, ensure_ascii=False)
                self.session.flush()
            if "weibo_public" not in enabled:
                enabled.append("weibo_public")
                row.enabled_sources = json.dumps(enabled, ensure_ascii=False)
                self.session.flush()
        return row

    def update(
        self,
        *,
        interval_minutes: int,
        enabled_sources: list[str],
        scheduler_enabled: int,
    ) -> MonitorSetting:
        if not 5 <= interval_minutes <= 1440:
            raise ValueError("采集周期必须在 5 到 1440 分钟之间")
        invalid = set(enabled_sources) - set(DEFAULT_SOURCES)
        if invalid:
            raise ValueError(f"未知采集来源: {', '.join(sorted(invalid))}")
        row = self.get_or_create()
        row.interval_minutes = interval_minutes
        row.enabled_sources = json.dumps(enabled_sources, ensure_ascii=False)
        row.scheduler_enabled = 1 if scheduler_enabled else 0
        self.session.flush()
        return row

    def update_run(
        self,
        *,
        status: str,
        message: str,
        run_at: datetime,
        batch_id: str = "",
    ) -> MonitorSetting:
        row = self.get_or_create()
        row.last_run_status = status
        row.last_run_message = message
        row.last_run_at = run_at
        row.last_batch_id = batch_id
        self.session.flush()
        return row
