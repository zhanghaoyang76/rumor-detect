from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock
from zoneinfo import ZoneInfo

import pytest

from database import Record
from monitoring.schemas.monitoring import ArticleResult, CollectedItem
from monitoring.services.crawler_service import CrawlerService
from monitoring.services.filter_service import build_fingerprint


class GoodCollector:
    async def collect(self):
        recent_time = datetime.now(ZoneInfo("Asia/Shanghai")).isoformat()
        return [
            CollectedItem(
                title="台风可能登陆",
                summary="部分地区有暴雨",
                platform="测试平台",
                publish_url="https://example.com/weather",
                publish_time=recent_time,
            ),
            CollectedItem(
                title="球队获得冠军",
                summary="体育新闻",
                platform="测试平台",
                publish_url="https://example.com/sport",
                publish_time=recent_time,
            ),
        ]


class BrokenCollector:
    async def collect(self):
        raise RuntimeError("blocked")


class OldCollector:
    async def collect(self):
        old_time = (
            datetime.now(ZoneInfo("Asia/Shanghai")) - timedelta(hours=73)
        ).isoformat()
        return [
            CollectedItem(
                title="台风即将登陆",
                summary="网传会造成毁灭性灾害",
                platform="旧文章",
                publish_url="https://example.com/old",
                publish_time=old_time,
            )
        ]


class FakeArticleService:
    def __init__(self, status="success"):
        self.status = status

    async def fetch(self, item):
        return ArticleResult(
            text=f"{item.title}\n{item.summary}",
            publish_time=item.publish_time,
            status=self.status,
            message="" if self.status == "success" else "正文获取失败",
        )


@pytest.mark.asyncio
async def test_run_filters_non_weather_and_survives_one_failed_source(session_factory):
    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"good": GoodCollector(), "bad": BrokenCollector()},
            detector=lambda text: (
                "夸大型谣言",
                0.81,
                {"非谣言": 0.05, "夸大型谣言": 0.81},
                "高风险",
            ),
            verifier=AsyncMock(return_value={"found": False}),
            article_service=FakeArticleService(),
        )
        result = await service.run(
            enabled_sources=["good", "bad"],
            keywords=["台风", "暴雨"],
        )
        assert result.collected_count == 2
        assert result.matched_count == 1
        assert result.saved_count == 1
        assert result.failed_sources == ["bad"]


@pytest.mark.asyncio
async def test_run_skips_duplicate_without_calling_detector_twice(session_factory):
    calls = []

    def detector(text):
        calls.append(text)
        return "非谣言", 0.9, {"非谣言": 0.9}, "高风险"

    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"good": GoodCollector()},
            detector=detector,
            verifier=AsyncMock(return_value={"found": False}),
            article_service=FakeArticleService(),
        )
        first = await service.run(enabled_sources=["good"], keywords=["台风"])
        second = await service.run(enabled_sources=["good"], keywords=["台风"])

        assert first.saved_count == 1
        assert second.saved_count == 0
        assert len(calls) == 1


@pytest.mark.asyncio
async def test_non_official_source_ignores_doubao_found_result(session_factory):
    detector = Mock(return_value=(
        "夸大型谣言",
        0.81,
        {"夸大型谣言": 0.81},
        "高风险",
    ))
    verifier = AsyncMock(return_value={
        "found": True,
        "publish_time": "2026-05-19",
        "platform": "国家应急广播",
        "url": "https://www.cneb.gov.cn/example",
    })
    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"good": GoodCollector()},
            detector=detector,
            verifier=verifier,
            article_service=FakeArticleService(),
        )
        result = await service.run(
            enabled_sources=["good"],
            keywords=["台风", "暴雨"],
        )
        saved = session.query(Record).one()
        assert result.saved_count == 1
        verifier.assert_not_called()
        detector.assert_called_once()
        assert saved.verification_status == "model"
        assert saved.rumor_type == "夸大型谣言"


@pytest.mark.asyncio
async def test_not_found_calls_model(session_factory):
    detector = Mock(return_value=(
        "误导型谣言",
        0.82,
        {"误导型谣言": 0.82},
        "高风险",
    ))
    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"good": GoodCollector()},
            detector=detector,
            verifier=AsyncMock(return_value={"found": False}),
            article_service=FakeArticleService(),
        )
        await service.run(enabled_sources=["good"], keywords=["台风"])
        saved = session.query(Record).one()
        detector.assert_called_once()
        assert saved.verification_status == "model"
        assert saved.rumor_type == "误导型谣言"


@pytest.mark.asyncio
async def test_verifier_failure_is_irrelevant_for_non_official_source(session_factory):
    detector = Mock(return_value=(
        "误导型谣言",
        0.75,
        {"误导型谣言": 0.75},
        "高风险",
    ))
    verifier = AsyncMock(side_effect=RuntimeError("timeout"))
    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"good": GoodCollector()},
            detector=detector,
            verifier=verifier,
            article_service=FakeArticleService(status="failed"),
        )
        await service.run(enabled_sources=["good"], keywords=["台风"])
        saved = session.query(Record).one()
        verifier.assert_not_called()
        detector.assert_called_once()
        assert saved.verification_status == "model"
        assert saved.rumor_type == "误导型谣言"
        assert saved.article_status == "failed"


@pytest.mark.asyncio
async def test_verifier_error_result_is_ignored_for_non_official_source(session_factory):
    detector = Mock(return_value=(
        "虚构型谣言",
        0.84,
        {"虚构型谣言": 0.84},
        "高风险",
    ))
    verifier = AsyncMock(return_value={
        "found": False,
        "verification_error": "豆包接口调用失败",
    })
    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"good": GoodCollector()},
            detector=detector,
            verifier=verifier,
            article_service=FakeArticleService(),
        )
        await service.run(enabled_sources=["good"], keywords=["台风"])
        saved = session.query(Record).one()
        verifier.assert_not_called()
        detector.assert_called_once()
        assert saved.verification_status == "model"
        assert saved.rumor_type == "虚构型谣言"


@pytest.mark.asyncio
async def test_old_items_are_discarded_before_verification(session_factory):
    verifier = AsyncMock(return_value={"found": False})
    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"old": OldCollector()},
            verifier=verifier,
            article_service=FakeArticleService(),
        )

        result = await service.run(enabled_sources=["old"], keywords=["台风"])

        assert result.matched_count == 0
        assert result.saved_count == 0
        verifier.assert_not_called()


@pytest.mark.asyncio
async def test_detector_receives_only_short_weather_claim_excerpt(session_factory):
    detector = Mock(return_value=(
        "伪科学型谣言",
        0.91,
        {"伪科学型谣言": 0.91},
        "高风险",
    ))

    class LongArticleService:
        async def fetch(self, item):
            return ArticleResult(
                text=(
                    "这是一段很长的作者介绍和旅游广告。"
                    "网传人工增雨会破坏大气层并造成长期干旱。"
                    "文章还说这种影响会持续几十年，千万不要相信专家。"
                    "最后是联系方式和广告合作说明。"
                ),
                publish_time=item.publish_time,
                status="success",
            )

    class RecentRumorCollector:
        async def collect(self):
            return [
                CollectedItem(
                    title="人工增雨真相",
                    summary="人工增雨会造成长期干旱",
                    platform="测试自媒体",
                    publish_url="https://example.com/recent-rumor",
                    publish_time=datetime.now(
                        ZoneInfo("Asia/Shanghai")
                    ).isoformat(),
                )
            ]

    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"recent": RecentRumorCollector()},
            detector=detector,
            verifier=AsyncMock(return_value={"found": False}),
            article_service=LongArticleService(),
        )

        await service.run(enabled_sources=["recent"], keywords=["人工增雨"])

        detected_text = detector.call_args.args[0]
        saved = session.query(Record).one()
        assert len(detected_text) <= 150
        assert "旅游广告" not in detected_text
        assert saved.content == detected_text
        assert saved.summary == detected_text


@pytest.mark.asyncio
async def test_recent_weather_claim_does_not_require_rumor_keyword(session_factory):
    detector = Mock(return_value=(
        "误导型谣言",
        0.78,
        {"误导型谣言": 0.78},
        "高风险",
    ))

    class BroadWeatherCollector:
        async def collect(self):
            return [
                CollectedItem(
                    title="未来三天气温将明显升高",
                    summary="部分自媒体称高温会持续整整一个月",
                    platform="普通气象文章",
                    publish_url="https://example.com/broad-weather",
                    publish_time=datetime.now(
                        ZoneInfo("Asia/Shanghai")
                    ).isoformat(),
                )
            ]

    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"broad": BroadWeatherCollector()},
            detector=detector,
            verifier=AsyncMock(return_value={"found": False}),
            article_service=FakeArticleService(),
        )

        result = await service.run(
            enabled_sources=["broad"],
            keywords=["气象谣言"],
        )

        assert result.matched_count == 1
        assert result.saved_count == 1
        detector.assert_called_once()


@pytest.mark.asyncio
async def test_missing_list_time_uses_recent_article_publish_time(session_factory):
    recent_time = datetime.now(ZoneInfo("Asia/Shanghai")).isoformat()
    detector = Mock(return_value=(
        "夸大型谣言",
        0.8,
        {"夸大型谣言": 0.8},
        "高风险",
    ))

    class MissingListTimeCollector:
        async def collect(self):
            return [
                CollectedItem(
                    title="局地暴雨将持续一个月",
                    summary="文章声称这次降雨史无前例",
                    platform="自媒体文章",
                    publish_url="https://example.com/missing-list-time",
                    publish_time="",
                )
            ]

    class ArticleWithTimeService:
        async def fetch(self, item):
            return ArticleResult(
                text="文章声称局地暴雨将持续一个月，属于史无前例的极端天气。",
                publish_time=recent_time,
                status="success",
            )

    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"missing": MissingListTimeCollector()},
            detector=detector,
            verifier=AsyncMock(return_value={"found": False}),
            article_service=ArticleWithTimeService(),
        )

        result = await service.run(
            enabled_sources=["missing"],
            keywords=["暴雨"],
        )

        assert result.matched_count == 1
        assert result.saved_count == 1


@pytest.mark.asyncio
async def test_authoritative_source_is_saved_as_non_rumor_without_doubao(
    session_factory,
):
    verifier = AsyncMock()
    detector = Mock()

    class OfficialCollector:
        async def collect(self):
            return [
                CollectedItem(
                    title="中央气象台发布暴雨预警",
                    summary="预计部分地区将出现强降雨",
                    platform="中国气象局",
                    publish_url="https://www.cma.gov.cn/article/recent",
                    publish_time=datetime.now(
                        ZoneInfo("Asia/Shanghai")
                    ).isoformat(),
                )
            ]

    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"official": OfficialCollector()},
            detector=detector,
            verifier=verifier,
            article_service=FakeArticleService(),
        )

        result = await service.run(
            enabled_sources=["official"],
            keywords=["暴雨"],
        )

        saved = session.query(Record).one()
        assert result.saved_count == 1
        assert saved.rumor_type == "非谣言"
        assert saved.verification_status == "official"
        assert saved.official_url == "https://www.cma.gov.cn/article/recent"
        verifier.assert_not_called()
        detector.assert_not_called()


@pytest.mark.asyncio
async def test_low_suspicion_non_official_weather_item_calls_local_model(
    session_factory,
):
    verifier = AsyncMock()
    detector = Mock(return_value=(
        "非谣言",
        0.92,
        {"非谣言": 0.92},
        "低风险",
    ))

    class NormalWeatherCollector:
        async def collect(self):
            return [
                CollectedItem(
                    title="今日天气预报",
                    summary="白天晴间多云，气温25摄氏度",
                    platform="普通天气",
                    publish_url="https://example.com/normal-weather",
                    publish_time=datetime.now(
                        ZoneInfo("Asia/Shanghai")
                    ).isoformat(),
                )
            ]

    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"normal": NormalWeatherCollector()},
            verifier=verifier,
            detector=detector,
            article_service=FakeArticleService(),
        )

        result = await service.run(
            enabled_sources=["normal"],
            keywords=["天气预报", "气温"],
        )

        assert result.saved_count == 1
        verifier.assert_not_called()
        detector.assert_called_once()
        from database import MonitorRawItem
        raw = session.query(MonitorRawItem).one()
        assert raw.screening_status == "detected"


@pytest.mark.asyncio
async def test_existing_raw_item_without_result_is_reprocessed(session_factory):
    from monitoring.repositories.raw_item_repository import RawItemRepository

    now = datetime.now(ZoneInfo("Asia/Shanghai")).isoformat()
    detector = Mock(return_value=(
        "误导型谣言",
        0.79,
        {"误导型谣言": 0.79},
        "高风险",
    ))

    class ExistingCollector:
        async def collect(self):
            return [
                CollectedItem(
                    title="局地降雨将持续",
                    summary="文章声称降雨会持续一个月",
                    platform="自媒体",
                    publish_url="https://example.com/existing-raw",
                    publish_time=now,
                )
            ]

    with session_factory() as session:
        RawItemRepository(session).create(
            title="局地降雨将持续",
            summary="旧摘要",
            content="旧内容",
            platform="自媒体",
            publish_url="https://example.com/existing-raw",
            publish_time=now,
            content_fingerprint=build_fingerprint("局地降雨将持续"),
            matched_keywords=["降雨"],
            suspicious_score=0,
        )
        session.commit()

        service = CrawlerService(
            session=session,
            collectors={"existing": ExistingCollector()},
            verifier=AsyncMock(),
            detector=detector,
            article_service=FakeArticleService(),
        )
        result = await service.run(
            enabled_sources=["existing"],
            keywords=["降雨"],
        )

        assert result.saved_count == 1
        assert session.query(Record).count() == 1
        from database import MonitorRawItem
        assert session.query(MonitorRawItem).count() == 1


@pytest.mark.asyncio
async def test_all_locally_filtered_candidates_go_directly_to_model(session_factory):
    verifier = AsyncMock(return_value={"found": False})
    detector = Mock(return_value=(
        "夸大型谣言",
        0.8,
        {"夸大型谣言": 0.8},
        "高风险",
    ))

    class ManySuspiciousCollector:
        async def collect(self):
            now = datetime.now(ZoneInfo("Asia/Shanghai")).isoformat()
            return [
                CollectedItem(
                    title=f"网传第{i}场暴雨会持续一个月",
                    summary="史上最强暴雨即将出现，马上转发",
                    platform="自媒体",
                    publish_url=f"https://example.com/suspicious-{i}",
                    publish_time=now,
                )
                for i in range(5)
            ]

    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"many": ManySuspiciousCollector()},
            verifier=verifier,
            detector=detector,
            article_service=FakeArticleService(),
            max_doubao_calls=2,
        )

        result = await service.run(
            enabled_sources=["many"],
            keywords=["暴雨"],
        )

        assert verifier.await_count == 0
        assert detector.call_count == 5
        assert result.saved_count == 5
        assert result.raw_saved_count == 5
        assert result.doubao_call_count == 0


@pytest.mark.asyncio
async def test_non_official_candidate_skips_doubao_and_calls_model(
    session_factory,
):
    verifier = AsyncMock()
    detector = Mock(return_value=(
        "夸大型谣言",
        0.86,
        {"夸大型谣言": 0.86},
        "高风险",
    ))

    class ToutiaoCollector:
        async def collect(self):
            return [
                CollectedItem(
                    title="广东变干：这场旱灾背后的严峻真相",
                    summary="文章声称这场干旱史无前例并将长期持续",
                    platform="今日头条",
                    publish_url="https://www.toutiao.com/article/123",
                    publish_time=datetime.now(
                        ZoneInfo("Asia/Shanghai")
                    ).isoformat(),
                )
            ]

    with session_factory() as session:
        service = CrawlerService(
            session=session,
            collectors={"toutiao": ToutiaoCollector()},
            verifier=verifier,
            detector=detector,
            article_service=FakeArticleService(),
        )

        result = await service.run(
            enabled_sources=["toutiao"],
            keywords=["干旱"],
        )

        saved = session.query(Record).one()
        assert result.saved_count == 1
        assert result.doubao_call_count == 0
        assert saved.verification_status == "model"
        assert saved.rumor_type == "夸大型谣言"
        verifier.assert_not_called()
        detector.assert_called_once()
