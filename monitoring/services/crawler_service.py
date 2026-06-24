from dataclasses import dataclass

from monitoring.repositories.record_repository import RecordRepository
from monitoring.repositories.raw_item_repository import RawItemRepository
from monitoring.config.defaults import (
    LOCAL_SUSPICIOUS_THRESHOLD,
    MAX_DOUBAO_CALLS_PER_RUN,
)
from monitoring.services.article_service import ArticleService
from monitoring.services.claim_excerpt_service import extract_weather_claim
from monitoring.services.detection_service import detect_text
from monitoring.services.filter_service import build_fingerprint, match_keywords
from monitoring.services.weather_relevance_service import (
    is_weather_claim,
    is_weather_content,
)
from monitoring.services.risk_priority_service import (
    prioritize_items,
    risk_priority_score,
)
from monitoring.services.time_filter_service import is_within_recent_hours
from monitoring.services.official_source_service import find_official_url


@dataclass(slots=True)
class CollectionResult:
    collected_count: int
    matched_count: int
    saved_count: int
    failed_sources: list[str]
    message: str
    raw_saved_count: int = 0
    doubao_call_count: int = 0


class CrawlerService:
    def __init__(
        self,
        *,
        session,
        collectors: dict,
        verifier,
        detector=detect_text,
        article_service=None,
        suspicious_threshold: int = LOCAL_SUSPICIOUS_THRESHOLD,
        max_doubao_calls: int = MAX_DOUBAO_CALLS_PER_RUN,
    ):
        self.session = session
        self.collectors = collectors
        self.detector = detector
        self.verifier = verifier
        self.article_service = article_service or ArticleService()
        self.suspicious_threshold = suspicious_threshold
        self.max_doubao_calls = max_doubao_calls

    async def run(
        self,
        *,
        enabled_sources: list[str],
        keywords: list[str],
        batch_id: str = "",
    ) -> CollectionResult:
        if not keywords:
            return CollectionResult(0, 0, 0, [], "关键词库为空，已停止检测")

        collected_count = 0
        matched_count = 0
        saved_count = 0
        raw_saved_count = 0
        failed_sources = []
        repository = RecordRepository(self.session)
        raw_repository = RawItemRepository(self.session)
        doubao_calls = 0

        for source in enabled_sources:
            collector = self.collectors.get(source)
            if collector is None:
                failed_sources.append(source)
                continue
            try:
                items = await collector.collect()
            except Exception:
                failed_sources.append(source)
                continue

            collected_count += len(items)
            for item in prioritize_items(items):
                if (
                    item.publish_time
                    and not is_within_recent_hours(item.publish_time)
                ):
                    continue
                matched = match_keywords(item.title, item.summary, keywords)
                preview_text = f"{item.title}\n{item.summary}".strip()
                if not is_weather_content(preview_text):
                    continue

                fingerprint = build_fingerprint(item.title)
                if repository.exists(
                    item.publish_url,
                    fingerprint,
                    batch_id=batch_id,
                ):
                    continue

                article = await self.article_service.fetch(item)
                effective_publish_time = article.publish_time or item.publish_time
                if not is_within_recent_hours(effective_publish_time):
                    continue
                text = extract_weather_claim(item.title, article.text)
                if not text or not is_weather_content(text):
                    continue
                suspicious_score = risk_priority_score(item.title, text)
                raw_row = raw_repository.find(item.publish_url, fingerprint)
                if raw_row:
                    raw_repository.refresh(
                        raw_row,
                        summary=text,
                        content=text,
                        publish_time=effective_publish_time,
                        matched_keywords=matched,
                        suspicious_score=suspicious_score,
                        batch_id=batch_id,
                    )
                else:
                    raw_row = raw_repository.create(
                        title=item.title,
                        summary=text,
                        content=text,
                        platform=item.platform,
                        publish_url=item.publish_url,
                        publish_time=effective_publish_time,
                        content_fingerprint=fingerprint,
                        matched_keywords=matched,
                        suspicious_score=suspicious_score,
                    )
                    raw_saved_count += 1

                try:
                    direct_official_url = find_official_url(
                        item.publish_url,
                        article.text,
                    )
                    if direct_official_url:
                        category = "非谣言"
                        confidence = 1.0
                        probabilities = {"非谣言": 1.0}
                        risk_level = "非谣言"
                        verification_status = "official"
                        official_publish_time = effective_publish_time
                        official_platform = item.platform
                        official_url = direct_official_url
                        verification_message = article.message
                        raw_repository.mark(
                            raw_row,
                            status="official",
                            reason="命中直接权威域名",
                        )
                    else:
                        raw_repository.mark(
                            raw_row,
                            status="detected",
                            reason="非权威气象内容直接进入本地模型",
                        )
                        matched_count += 1
                        category, confidence, probabilities, risk_level = self.detector(text)
                        verification_status = "model"
                        official_publish_time = ""
                        official_platform = ""
                        official_url = ""
                        verification_message = article.message

                    repository.create_network_record(
                        title=item.title,
                        summary=text,
                        content=text,
                        platform=item.platform,
                        publish_url=item.publish_url,
                        publish_time=effective_publish_time,
                        category=category,
                        confidence=confidence,
                        risk_level=risk_level,
                        all_confidences=probabilities,
                        matched_keywords=matched,
                        data_status="realtime",
                        content_fingerprint=fingerprint,
                        article_status=article.status,
                        verification_status=verification_status,
                        official_publish_time=official_publish_time,
                        official_platform=official_platform,
                        official_url=official_url,
                        verification_message=verification_message,
                        batch_id=batch_id,
                    )
                    saved_count += 1
                except Exception as exc:
                    raw_repository.mark(
                        raw_row,
                        status="verification_failed",
                        reason=str(exc),
                    )
                    repository.create_network_record(
                        title=item.title,
                        summary=text,
                        content=text,
                        platform=item.platform,
                        publish_url=item.publish_url,
                        publish_time=effective_publish_time,
                        category="核查失败",
                        confidence=0.0,
                        risk_level="",
                        all_confidences={},
                        matched_keywords=matched,
                        data_status="realtime",
                        content_fingerprint=fingerprint,
                        article_status=article.status,
                        verification_status="failed",
                        verification_message=str(exc),
                        batch_id=batch_id,
                    )
                    saved_count += 1

        self.session.commit()
        status = "partial" if failed_sources else "success"
        message = (
            f"{status}: 采集 {collected_count} 条，"
            f"原始池新增 {raw_saved_count} 条，"
            f"本地模型候选 {matched_count} 条，"
            f"检测结果保存 {saved_count} 条"
        )
        return CollectionResult(
            collected_count=collected_count,
            matched_count=matched_count,
            saved_count=saved_count,
            failed_sources=failed_sources,
            message=message,
            raw_saved_count=raw_saved_count,
            doubao_call_count=doubao_calls,
        )
