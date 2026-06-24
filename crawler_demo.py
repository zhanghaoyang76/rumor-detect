import asyncio

from monitoring.collectors.registry import COLLECTORS
from monitoring.services.article_service import ArticleService
from monitoring.services.claim_excerpt_service import extract_weather_claim
from monitoring.services.time_filter_service import is_within_recent_hours
from monitoring.services.weather_relevance_service import is_weather_claim


async def collect_source(source_name, collector):
    try:
        items = await collector.collect()
        return source_name, items, None
    except Exception as error:
        return source_name, [], str(error)


async def main():
    article_service = ArticleService()

    results = await asyncio.gather(*[
        collect_source(name, collector)
        for name, collector in COLLECTORS.items()
    ])

    for source_name, items, error in results:
        print(f"\n{'=' * 80}")
        print(f"来源：{source_name}")

        if error:
            print(f"采集失败：{error}")
            continue

        kept = []

        for item in items:
            if not is_within_recent_hours(item.publish_time):
                continue

            article = await article_service.fetch(item)
            original_text = article.text

            excerpt = extract_weather_claim(item.title, original_text)

            if not excerpt or not is_weather_claim(excerpt):
                continue

            kept.append((item, original_text, excerpt))

        print(f"原始数量：{len(items)}")
        print(f"过滤后数量：{len(kept)}")

        for index, (item, original_text, excerpt) in enumerate(kept, 1):
            print(f"\n【{index}】{item.title}")
            print(f"平台：{item.platform}")
            print(f"时间：{item.publish_time}")
            print(f"原始内容：\n{original_text}")
            print(f"\n过滤后内容：\n{excerpt}")
            print(f"原文链接：{item.publish_url}")
            print("-" * 80)


if __name__ == "__main__":
    asyncio.run(main())