import json
from collections.abc import Generator

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field

from database import get_session
from monitoring.config.defaults import DEFAULT_SOURCES
from monitoring.repositories.keyword_repository import KeywordRepository
from monitoring.repositories.record_repository import RecordRepository, record_to_dict
from monitoring.repositories.raw_item_repository import (
    RawItemRepository,
    raw_item_to_dict,
)
from monitoring.repositories.setting_repository import SettingRepository
from monitoring.services.cache_service import CacheService
from monitoring.services.detection_service import detect_text
from monitoring.services.official_source_service import find_official_url
from doubao_api import verify_official_publish


router = APIRouter()
_scheduler = None
_record_verifier = verify_official_publish
_record_detector = detect_text


class KeywordCreate(BaseModel):
    keyword: str = Field(min_length=1, max_length=100)


class KeywordUpdate(BaseModel):
    keyword: str = Field(min_length=1, max_length=100)
    enabled: int = 1


class SettingUpdate(BaseModel):
    interval_minutes: int = Field(ge=5, le=1440)
    enabled_sources: list[str]
    scheduler_enabled: int = 1


def get_db() -> Generator:
    with get_session() as session:
        yield session


def require_local_admin(x_admin: str = Header(default="0")):
    if x_admin != "1":
        raise HTTPException(status_code=403, detail="仅管理员可执行此操作")


def set_scheduler(scheduler) -> None:
    global _scheduler
    _scheduler = scheduler


def setting_to_dict(row) -> dict:
    return {
        "interval_minutes": row.interval_minutes,
        "enabled_sources": json.loads(row.enabled_sources or "[]"),
        "scheduler_enabled": row.scheduler_enabled,
        "last_run_at": row.last_run_at.isoformat() if row.last_run_at else "",
        "last_run_status": row.last_run_status,
        "last_run_message": row.last_run_message,
        "last_batch_id": row.last_batch_id,
    }


@router.get("/raw-items")
def list_raw_items(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    session=Depends(get_db),
):
    items, total = RawItemRepository(session).list_items(
        page=page,
        page_size=page_size,
    )
    return {
        "success": True,
        "data": {
            "items": [raw_item_to_dict(item) for item in items],
            "total": total,
            "page": page,
            "page_size": page_size,
        },
    }


@router.get("/records")
def list_records(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    platform: str | None = None,
    category: str | None = None,
    keyword: str | None = None,
    data_status: str | None = None,
    session=Depends(get_db),
):
    records, total = RecordRepository(session).list_records(
        platform=platform,
        category=category,
        keyword=keyword,
        data_status=data_status,
        page=page,
        page_size=page_size,
        batch_id=SettingRepository(session).get_or_create().last_batch_id,
    )
    setting = SettingRepository(session).get_or_create()
    if not setting.last_batch_id and (
        total == 0 or setting.last_run_status == "failed"
    ):
        fallback = CacheService(session).fallback(page_size)
        return {
            "success": True,
            "data": {
                "items": fallback["items"],
                "total": len(fallback["items"]),
                "page": 1,
                "page_size": page_size,
                "data_status": fallback["data_status"],
                "batch_id": "",
            },
        }
    return {
        "success": True,
        "data": {
            "items": [record_to_dict(record) for record in records],
            "total": total,
            "page": page,
            "page_size": page_size,
            "batch_id": setting.last_batch_id,
        },
    }


@router.get("/records/{record_id}")
def get_record(record_id: int, session=Depends(get_db)):
    record = RecordRepository(session).get(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="监测记录不存在")
    return {"success": True, "data": record_to_dict(record)}


@router.post(
    "/records/{record_id}/retry",
    dependencies=[Depends(require_local_admin)],
)
async def retry_record(record_id: int, session=Depends(get_db)):
    record = RecordRepository(session).get(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="监测记录不存在")
    if record.verification_status != "failed":
        raise HTTPException(status_code=400, detail="该记录不需要重新核查")

    try:
        official_url = find_official_url(record.publish_url, record.content)
        if official_url:
            record.rumor_type = "非谣言"
            record.is_rumor = 0
            record.confidence = 1.0
            record.risk_level = "非谣言"
            record.all_confidences = json.dumps(
                {"非谣言": 1.0},
                ensure_ascii=False,
            )
            record.verification_status = "official"
            record.official_publish_time = record.publish_time
            record.official_platform = record.publish_platform
            record.official_url = official_url
        else:
            category, confidence, probabilities, risk_level = _record_detector(
                record.content
            )
            record.rumor_type = category
            record.is_rumor = 0 if category == "非谣言" else 1
            record.confidence = confidence
            record.risk_level = risk_level
            record.all_confidences = json.dumps(
                probabilities,
                ensure_ascii=False,
            )
            record.verification_status = "model"
        record.verification_message = ""
        session.flush()
        return {"success": True, "data": record_to_dict(record)}
    except Exception as exc:
        record.verification_message = str(exc)
        session.flush()
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/collect")
async def collect_now():
    if _scheduler is None:
        return {"success": False, "message": "采集调度器尚未启动"}
    result = await _scheduler.run_now()
    return {"success": result["started"], "data": result, "message": result["message"]}


@router.get("/status")
def get_status(session=Depends(get_db)):
    setting = SettingRepository(session).get_or_create()
    data = setting_to_dict(setting)
    data["running"] = bool(_scheduler and _scheduler.is_running())
    data["available_sources"] = DEFAULT_SOURCES
    return {"success": True, "data": data}


@router.get("/keywords")
def list_keywords(session=Depends(get_db)):
    rows = KeywordRepository(session).list_all()
    return {
        "success": True,
        "data": [
            {"id": row.id, "keyword": row.keyword, "enabled": row.enabled}
            for row in rows
        ],
    }


@router.post("/keywords", dependencies=[Depends(require_local_admin)])
def create_keyword(payload: KeywordCreate, session=Depends(get_db)):
    row = KeywordRepository(session).create(payload.keyword)
    return {
        "success": True,
        "data": {"id": row.id, "keyword": row.keyword, "enabled": row.enabled},
    }


@router.put("/keywords/{keyword_id}", dependencies=[Depends(require_local_admin)])
def update_keyword(keyword_id: int, payload: KeywordUpdate, session=Depends(get_db)):
    try:
        row = KeywordRepository(session).update(
            keyword_id,
            keyword=payload.keyword,
            enabled=payload.enabled,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "success": True,
        "data": {"id": row.id, "keyword": row.keyword, "enabled": row.enabled},
    }


@router.delete("/keywords/{keyword_id}", dependencies=[Depends(require_local_admin)])
def delete_keyword(keyword_id: int, session=Depends(get_db)):
    if not KeywordRepository(session).delete(keyword_id):
        raise HTTPException(status_code=404, detail="关键词不存在")
    return {"success": True, "message": "删除成功"}


@router.get("/settings")
def get_settings(session=Depends(get_db)):
    row = SettingRepository(session).get_or_create()
    return {"success": True, "data": setting_to_dict(row)}


@router.put("/settings", dependencies=[Depends(require_local_admin)])
def update_settings(payload: SettingUpdate, session=Depends(get_db)):
    try:
        row = SettingRepository(session).update(
            interval_minutes=payload.interval_minutes,
            enabled_sources=payload.enabled_sources,
            scheduler_enabled=payload.scheduler_enabled,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if _scheduler:
        _scheduler.reschedule(row.interval_minutes, bool(row.scheduler_enabled))
    return {"success": True, "data": setting_to_dict(row)}
