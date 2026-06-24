import json
from datetime import datetime
from uuid import uuid4

from database import get_session
from monitoring.collectors.registry import COLLECTORS
from monitoring.repositories.keyword_repository import KeywordRepository
from monitoring.repositories.setting_repository import SettingRepository
from monitoring.services.crawler_service import CrawlerService
from monitoring.services.scheduler_service import MonitoringScheduler
from doubao_api import verify_official_publish


async def run_collection():
    batch_id = uuid4().hex
    with get_session() as session:
        setting_repo = SettingRepository(session)
        setting = setting_repo.get_or_create()
        result = await CrawlerService(
            session=session,
            collectors=COLLECTORS,
            verifier=verify_official_publish,
        ).run(
            enabled_sources=json.loads(setting.enabled_sources or "[]"),
            keywords=KeywordRepository(session).enabled_values(),
            batch_id=batch_id,
        )
        status = "partial" if result.failed_sources else "success"
        if result.failed_sources and result.saved_count == 0:
            status = "failed"
        setting_repo.update_run(
            status=status,
            message=result.message,
            run_at=datetime.now(),
            batch_id=batch_id,
        )
        return {
            "collected_count": result.collected_count,
            "matched_count": result.matched_count,
            "saved_count": result.saved_count,
            "raw_saved_count": result.raw_saved_count,
            "doubao_call_count": result.doubao_call_count,
            "failed_sources": result.failed_sources,
            "message": result.message,
            "batch_id": batch_id,
        }


def create_scheduler() -> MonitoringScheduler:
    return MonitoringScheduler(job=run_collection)
