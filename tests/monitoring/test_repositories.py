from database import MonitorKeyword, MonitorSetting, Record
from monitoring.repositories.keyword_repository import KeywordRepository
from monitoring.repositories.record_repository import RecordRepository, record_to_dict
from monitoring.repositories.setting_repository import SettingRepository


def test_monitoring_models_persist_required_fields(session_factory):
    with session_factory() as session:
        keyword = MonitorKeyword(keyword="台风", enabled=1)
        setting = MonitorSetting(
            id=1,
            interval_minutes=30,
            enabled_sources='["cma"]',
            scheduler_enabled=1,
        )
        record = Record(
            content="台风测试新闻",
            record_source="network",
            title="台风测试",
            summary="摘要",
            all_confidences='{"非谣言": 0.1, "虚构型谣言": 0.9}',
            matched_keywords='["台风"]',
            data_status="realtime",
            content_fingerprint="fingerprint-1",
        )
        session.add_all([keyword, setting, record])
        session.commit()

        saved = session.query(Record).one()
        assert saved.record_source == "network"
        assert saved.content_fingerprint == "fingerprint-1"
        assert session.query(MonitorKeyword).one().keyword == "台风"
        assert session.query(MonitorSetting).one().interval_minutes == 30


def test_record_repository_prevents_duplicate_url_or_fingerprint(session_factory):
    with session_factory() as session:
        repo = RecordRepository(session)
        repo.create_network_record(
            title="暴雨新闻",
            summary="摘要",
            content="暴雨新闻 摘要",
            platform="测试平台",
            publish_url="https://example.com/1",
            publish_time="2026-06-22",
            category="非谣言",
            confidence=0.8,
            risk_level="高风险",
            all_confidences={"非谣言": 0.8},
            matched_keywords=["暴雨"],
            data_status="realtime",
            content_fingerprint="same",
        )
        assert repo.exists("https://example.com/1", "other") is True
        assert repo.exists("https://example.com/2", "same") is True


def test_keyword_repository_returns_only_enabled_keywords(session_factory):
    with session_factory() as session:
        repo = KeywordRepository(session)
        repo.create("台风")
        disabled = repo.create("高温")
        repo.update(disabled.id, keyword="高温", enabled=0)
        assert repo.enabled_values() == ["台风"]


def test_existing_settings_gain_new_public_article_sources(session_factory):
    with session_factory() as session:
        setting = SettingRepository(session).get_or_create()
        setting.enabled_sources = (
            '["baidu","toutiao","toutiao_articles","sohu_articles"]'
        )
        session.flush()

        refreshed = SettingRepository(session).get_or_create()

        assert "weibo_public" in refreshed.enabled_sources
        assert "general_news_articles" in refreshed.enabled_sources
        assert "self_media_articles" in refreshed.enabled_sources
        assert "official_weather_articles" in refreshed.enabled_sources
        assert "toutiao_articles" not in refreshed.enabled_sources
        assert "sohu_articles" not in refreshed.enabled_sources


def test_record_repository_serializes_verification_fields(session_factory):
    with session_factory() as session:
        repo = RecordRepository(session)
        record = repo.create_network_record(
            title="雷雨大风预警",
            summary="摘要",
            content="完整正文",
            platform="新闻平台",
            publish_url="https://example.com/news",
            publish_time="2026-05-19",
            category="非谣言",
            confidence=1.0,
            risk_level="非谣言",
            all_confidences={"非谣言": 1.0},
            matched_keywords=["雷雨大风"],
            data_status="realtime",
            content_fingerprint="official-record",
            article_status="failed",
            verification_status="official",
            official_publish_time="2026-05-19",
            official_platform="国家应急广播",
            official_url="https://www.cneb.gov.cn/example",
            verification_message="正文获取失败，使用标题和摘要",
        )
        data = record_to_dict(record)
        assert data["article_status"] == "failed"
        assert data["verification_status"] == "official"
        assert data["official_platform"] == "国家应急广播"
        assert data["official_url"] == "https://www.cneb.gov.cn/example"


def test_record_repository_lists_only_requested_collection_batch(
    session_factory,
):
    with session_factory() as session:
        repo = RecordRepository(session)
        common = {
            "summary": "气象内容",
            "content": "预计局地降雨将持续。",
            "platform": "测试",
            "publish_time": "2026-06-23",
            "category": "非谣言",
            "confidence": 0.9,
            "risk_level": "低风险",
            "all_confidences": {"非谣言": 0.9},
            "matched_keywords": ["降雨"],
            "data_status": "realtime",
        }
        repo.create_network_record(
            title="旧批次",
            publish_url="https://example.com/old-batch",
            content_fingerprint="old-batch",
            batch_id="batch-old",
            **common,
        )
        repo.create_network_record(
            title="新批次",
            publish_url="https://example.com/new-batch",
            content_fingerprint="new-batch",
            batch_id="batch-new",
            **common,
        )

        records, total = repo.list_records(
            batch_id="batch-new",
            page=1,
            page_size=20,
        )

        assert total == 1
        assert records[0].title == "新批次"
