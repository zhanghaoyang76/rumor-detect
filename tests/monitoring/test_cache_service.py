from monitoring.services.cache_service import CacheService


def test_cache_service_uses_demo_data_when_database_is_empty(session_factory):
    with session_factory() as session:
        result = CacheService(session).fallback()
        assert result["data_status"] == "demo"
        assert result["items"]
        assert result["items"][0]["publish_platform"] == "历史演示数据"
