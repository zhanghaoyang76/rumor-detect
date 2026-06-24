from monitoring.collectors.baidu import BaiduCollector
from monitoring.collectors.cma import CmaCollector
from monitoring.collectors.thepaper import ThePaperCollector
from monitoring.collectors.toutiao import ToutiaoCollector
from monitoring.collectors.weather_cn import WeatherCnCollector
from monitoring.collectors.public_articles import PublicArticleSearchCollector
from monitoring.collectors.weibo_public import WeiboPublicCollector
from monitoring.config.source_catalog import ARTICLE_SOURCE_GROUPS


COLLECTORS = {
    "baidu": BaiduCollector(),
    "toutiao": ToutiaoCollector(),
    "thepaper": ThePaperCollector(),
    "cma": CmaCollector(),
    "weather_cn": WeatherCnCollector(),
    "toutiao_articles": PublicArticleSearchCollector(
        source="toutiao_articles",
        platform="今日头条文章",
        domains=("toutiao.com",),
    ),
    "baijiahao_articles": PublicArticleSearchCollector(
        source="baijiahao_articles",
        platform="百家号文章",
        domains=("baijiahao.baidu.com", "mbd.baidu.com"),
    ),
    "sohu_articles": PublicArticleSearchCollector(
        source="sohu_articles",
        platform="搜狐号文章",
        domains=("sohu.com",),
    ),
    "netease_articles": PublicArticleSearchCollector(
        source="netease_articles",
        platform="网易号文章",
        domains=("163.com",),
    ),
    "weibo_public": WeiboPublicCollector(),
}

COLLECTORS.update({
    source: PublicArticleSearchCollector(
        source=source,
        platform=config["platform"],
        domains=config["domains"],
        max_items=config["max_items"],
        max_queries=config["max_queries"],
    )
    for source, config in ARTICLE_SOURCE_GROUPS.items()
})
