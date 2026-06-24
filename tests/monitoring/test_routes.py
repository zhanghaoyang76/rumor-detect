from fastapi import FastAPI
from fastapi.testclient import TestClient

from monitoring.repositories.record_repository import RecordRepository
from monitoring.repositories.raw_item_repository import RawItemRepository
from monitoring.routes import monitoring as monitoring_routes
from monitoring.routes.monitoring import get_db, router


def create_test_app(session_factory):
    app = FastAPI()
    app.include_router(router, prefix="/api/monitoring")

    def override_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    return app


def test_monitoring_status_is_readable(session_factory):
    client = TestClient(create_test_app(session_factory))
    response = client.get("/api/monitoring/status")
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_raw_collection_pool_is_readable(session_factory):
    with session_factory() as session:
        RawItemRepository(session).create(
            title="局地降雨文章",
            summary="预计局地降雨增多",
            content="预计局地降雨增多。",
            platform="综合新闻文章",
            publish_url="https://example.com/raw-weather",
            publish_time="2026-06-23",
            content_fingerprint="route-raw-weather",
            matched_keywords=["降雨"],
            suspicious_score=0,
        )
        session.commit()

    client = TestClient(create_test_app(session_factory))
    response = client.get("/api/monitoring/raw-items")

    assert response.status_code == 200
    assert response.json()["data"]["total"] == 1
    assert response.json()["data"]["items"][0]["title"] == "局地降雨文章"


def test_user_records_show_only_latest_batch_without_demo_fallback(
    session_factory,
):
    with session_factory() as session:
        setting = monitoring_routes.SettingRepository(session).get_or_create()
        setting.last_batch_id = "batch-empty"
        setting.last_run_status = "success"
        session.commit()

    client = TestClient(create_test_app(session_factory))
    response = client.get("/api/monitoring/records")

    assert response.status_code == 200
    assert response.json()["data"]["items"] == []
    assert response.json()["data"]["total"] == 0
    assert response.json()["data"]["batch_id"] == "batch-empty"


def test_logged_in_user_can_start_collection_without_admin_header(
    session_factory,
    monkeypatch,
):
    class FakeScheduler:
        async def run_now(self):
            return {"started": True, "message": "采集完成", "result": {}}

    monkeypatch.setattr(monitoring_routes, "_scheduler", FakeScheduler())
    client = TestClient(create_test_app(session_factory))
    response = client.post("/api/monitoring/collect")
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_admin_retry_sends_non_official_record_directly_to_model(
    session_factory,
    monkeypatch,
):
    with session_factory() as session:
        record = RecordRepository(session).create_network_record(
            title="台风预警",
            summary="沿海风力增强",
            content="台风预计登陆，沿海风力达到9级",
            platform="测试平台",
            publish_url="https://example.com/news",
            publish_time="",
            category="核查失败",
            confidence=0.0,
            risk_level="",
            all_confidences={},
            matched_keywords=["台风"],
            data_status="realtime",
            content_fingerprint="retry-record",
            verification_status="failed",
            verification_message="timeout",
        )
        session.commit()
        record_id = record.id

    async def forbidden_verifier(text):
        raise AssertionError("非权威来源不应调用豆包")

    monkeypatch.setattr(monitoring_routes, "_record_verifier", forbidden_verifier)
    monkeypatch.setattr(
        monitoring_routes,
        "_record_detector",
        lambda text: (
            "夸大型谣言",
            0.88,
            {"夸大型谣言": 0.88},
            "高风险",
        ),
    )
    client = TestClient(create_test_app(session_factory))
    response = client.post(
        f"/api/monitoring/records/{record_id}/retry",
        headers={"X-Admin": "1"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["verification_status"] == "model"
    assert response.json()["data"]["category"] == "夸大型谣言"
