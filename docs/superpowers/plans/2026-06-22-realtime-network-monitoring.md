# 实时网络监测模块 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在现有气象谣言识别系统中增加独立、可配置、可缓存兜底的新闻网络监测模块，并让网络记录复用现有模型结果页和治理策略流程。

**Architecture:** 后端新增独立 `monitoring/` 包，每个平台使用独立采集器并输出统一数据结构；服务层负责关键词筛选、去重、模型调用、缓存回退和调度。数据库复用 `identification_records`，只增加网络记录所需字段，并新增关键词和单行设置表；前端通过独立监测组件接入首页标签页和管理员后台。

**Tech Stack:** Python 3、FastAPI、SQLAlchemy、MySQL、httpx、BeautifulSoup4、APScheduler、pytest、Vue 3、Element Plus、Axios、Vitest。

---

## 实施前约束

- 当前目录 `D:\Project\rumor-detect` 不是 Git 仓库，因此下列“提交”步骤只有在执行前已初始化或迁移到 Git 仓库时才运行；否则记录验证结果并继续，不擅自执行 `git init`。
- 当前项目后端没有令牌式鉴权。首期保持现状：前端仅向管理员显示配置操作，后端管理接口使用 `X-Admin: 1` 做本地演示级保护。它不是生产安全机制。
- 不绕过登录、验证码、签名或平台访问限制。
- 实时采集只保存标题、摘要、来源、发布时间和原文链接。
- 开发时使用保存的 HTML 样本测试解析器，避免测试依赖公网。

## 文件结构

### 后端新增

- `monitoring/__init__.py`：包入口。
- `monitoring/config/defaults.py`：默认关键词、平台配置、超时和请求头。
- `monitoring/schemas/monitoring.py`：统一采集条目、状态和 API 数据结构。
- `monitoring/collectors/base.py`：采集器协议、HTTP 公共能力和采集异常。
- `monitoring/collectors/baidu.py`：百度热搜公开页面解析。
- `monitoring/collectors/toutiao.py`：今日头条热榜公开页面解析。
- `monitoring/collectors/thepaper.py`：澎湃新闻公开页面解析。
- `monitoring/collectors/cma.py`：中国气象局公开页面解析。
- `monitoring/collectors/weather_cn.py`：中国天气网公开页面解析。
- `monitoring/collectors/registry.py`：采集器注册表。
- `monitoring/repositories/record_repository.py`：监测记录查询、去重和保存。
- `monitoring/repositories/keyword_repository.py`：关键词增删改查。
- `monitoring/repositories/setting_repository.py`：单行采集设置读写。
- `monitoring/services/filter_service.py`：文本规范化、指纹和关键词匹配。
- `monitoring/services/detection_service.py`：复用 `predict_rumor` 和现有风险等级。
- `monitoring/services/cache_service.py`：缓存/演示数据回退。
- `monitoring/services/crawler_service.py`：一次完整采集编排。
- `monitoring/services/scheduler_service.py`：定时任务和防重入。
- `monitoring/routes/monitoring.py`：`/api/monitoring` 路由。
- `monitoring/demo_data/historical_cases.json`：明确标注的历史演示案例。

### 后端修改

- `database.py`：扩展 `Record`，新增 `MonitorKeyword`、`MonitorSetting` 和幂等迁移。
- `app.py`：注册监测路由并在 lifespan 中启动/停止调度器。
- `requirements.txt`：增加采集、调度和测试依赖。

### 后端测试

- `tests/conftest.py`：隔离 SQLite 测试数据库和依赖替换。
- `tests/fixtures/monitoring/*.html`：五个平台的最小脱敏页面样本。
- `tests/monitoring/test_filter_service.py`
- `tests/monitoring/test_collectors.py`
- `tests/monitoring/test_repositories.py`
- `tests/monitoring/test_crawler_service.py`
- `tests/monitoring/test_scheduler_service.py`
- `tests/monitoring/test_routes.py`

### 前端新增

- `frontend/src/api/monitoring.js`：监测 API。
- `frontend/src/components/monitoring/MonitoringStatus.vue`
- `frontend/src/components/monitoring/MonitoringFilters.vue`
- `frontend/src/components/monitoring/MonitoringList.vue`
- `frontend/src/components/monitoring/MonitoringPanel.vue`
- `frontend/src/components/monitoring/MonitoringSettings.vue`
- `frontend/src/components/monitoring/KeywordManager.vue`
- `frontend/src/components/monitoring/__tests__/MonitoringPanel.spec.js`

### 前端修改

- `frontend/src/views/Home.vue`：加入“手动检测 / 网络监测”标签页。
- `frontend/src/views/Result.vue`：支持网络来源元数据和原文链接。
- `frontend/src/views/Admin.vue`：加入监测配置菜单和独立组件。
- `frontend/src/api/index.js`：补齐网络详情复用所需导出。
- `frontend/package.json`：加入 Vitest 和 Vue Test Utils。

## Task 1：建立测试基础与依赖

**Files:**
- Modify: `requirements.txt`
- Create: `tests/conftest.py`
- Modify: `frontend/package.json`

- [ ] **Step 1: 增加后端依赖**

将以下依赖加入 `requirements.txt`：

```text
beautifulsoup4==4.12.3
apscheduler==3.10.4
pytest==8.2.2
pytest-asyncio==0.23.7
```

- [ ] **Step 2: 安装后端依赖**

Run:

```powershell
python -m pip install -r requirements.txt
```

Expected: 命令退出码为 `0`，且 `python -m pytest --version` 输出 pytest 版本。

- [ ] **Step 3: 创建测试数据库依赖夹具**

创建 `tests/conftest.py`：

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base


@pytest.fixture()
def session_factory():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    try:
        yield factory
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
```

- [ ] **Step 4: 增加前端测试依赖与命令**

在 `frontend/package.json` 中增加：

```json
{
  "scripts": {
    "test": "vitest run"
  },
  "devDependencies": {
    "@vue/test-utils": "^2.4.6",
    "jsdom": "^24.1.0",
    "vitest": "^1.6.0"
  }
}
```

保留现有 `dev`、`build`、`preview`、Vite 和 Vue 插件配置。

- [ ] **Step 5: 安装前端依赖并验证基线**

Run:

```powershell
npm install
npm run build
```

Workdir: `D:\Project\rumor-detect\frontend`

Expected: Vite 构建成功，无编译错误。

- [ ] **Step 6: 提交（仅 Git 可用时）**

```powershell
git add requirements.txt tests/conftest.py frontend/package.json frontend/package-lock.json
git commit -m "test: add monitoring test infrastructure"
```

## Task 2：扩展数据库并实现幂等迁移

**Files:**
- Modify: `database.py`
- Test: `tests/monitoring/test_repositories.py`

- [ ] **Step 1: 写数据库模型失败测试**

创建 `tests/monitoring/test_repositories.py`：

```python
from database import MonitorKeyword, MonitorSetting, Record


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
```

- [ ] **Step 2: 运行测试并确认失败**

Run:

```powershell
python -m pytest tests/monitoring/test_repositories.py -v
```

Expected: FAIL，提示无法导入 `MonitorKeyword` 或 `MonitorSetting`。

- [ ] **Step 3: 扩展 SQLAlchemy 模型**

在 `database.py` 中为 `Record` 增加：

```python
record_source = Column(String(20), default="manual", nullable=False)
title = Column(String(500), default="")
summary = Column(Text, default="")
all_confidences = Column(Text, default="{}")
matched_keywords = Column(Text, default="[]")
data_status = Column(String(20), default="realtime")
content_fingerprint = Column(String(64), default="", index=True)
```

新增模型：

```python
class MonitorKeyword(Base):
    __tablename__ = "monitor_keywords"

    id = Column(Integer, primary_key=True, autoincrement=True)
    keyword = Column(String(100), unique=True, nullable=False)
    enabled = Column(SmallInteger, default=1, nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class MonitorSetting(Base):
    __tablename__ = "monitor_settings"

    id = Column(Integer, primary_key=True, default=1)
    interval_minutes = Column(Integer, default=30, nullable=False)
    enabled_sources = Column(Text, default='["baidu","toutiao","thepaper","cma","weather_cn"]')
    scheduler_enabled = Column(SmallInteger, default=1, nullable=False)
    last_run_at = Column(DateTime, nullable=True)
    last_run_status = Column(String(20), default="")
    last_run_message = Column(Text, default="")
```

- [ ] **Step 4: 增加 MySQL 幂等列迁移**

在 `database.py` 中增加 `migrate_monitoring_schema(engine)`。使用 SQLAlchemy inspector 检查列是否存在，再逐条执行 MySQL `ALTER TABLE`：

```python
from sqlalchemy import inspect, text


def migrate_monitoring_schema(engine):
    required_columns = {
        "record_source": "VARCHAR(20) NOT NULL DEFAULT 'manual'",
        "title": "VARCHAR(500) NOT NULL DEFAULT ''",
        "summary": "TEXT",
        "all_confidences": "TEXT",
        "matched_keywords": "TEXT",
        "data_status": "VARCHAR(20) NOT NULL DEFAULT 'realtime'",
        "content_fingerprint": "VARCHAR(64) NOT NULL DEFAULT ''",
    }
    existing = {item["name"] for item in inspect(engine).get_columns("identification_records")}
    with engine.begin() as connection:
        for name, definition in required_columns.items():
            if name not in existing:
                connection.execute(
                    text(f"ALTER TABLE identification_records ADD COLUMN {name} {definition}")
                )
```

在 `Base.metadata.create_all(engine)` 后调用该函数。然后插入默认关键词和 `id=1` 的默认设置；仅当记录不存在时插入。

- [ ] **Step 5: 运行数据库测试**

Run:

```powershell
python -m pytest tests/monitoring/test_repositories.py -v
```

Expected: PASS。

- [ ] **Step 6: 验证真实数据库迁移可重复执行**

Run:

```powershell
python -c "from database import init_database; init_database(); init_database()"
```

Expected: 两次初始化均成功，不出现重复列或重复关键词错误。

- [ ] **Step 7: 提交（仅 Git 可用时）**

```powershell
git add database.py tests/monitoring/test_repositories.py
git commit -m "feat: add monitoring database fields and settings"
```

## Task 3：实现统一数据结构、关键词筛选和去重

**Files:**
- Create: `monitoring/__init__.py`
- Create: `monitoring/schemas/monitoring.py`
- Create: `monitoring/config/defaults.py`
- Create: `monitoring/services/filter_service.py`
- Test: `tests/monitoring/test_filter_service.py`

- [ ] **Step 1: 写筛选与指纹失败测试**

创建 `tests/monitoring/test_filter_service.py`：

```python
from monitoring.services.filter_service import build_fingerprint, match_keywords


def test_match_keywords_uses_title_and_summary_without_duplicates():
    result = match_keywords("台风登陆", "台风将带来暴雨", ["台风", "暴雨", "高温"])
    assert result == ["台风", "暴雨"]


def test_build_fingerprint_ignores_spacing_and_punctuation():
    first = build_fingerprint("台风“海燕”即将登陆！")
    second = build_fingerprint("台风 海燕 即将登陆")
    assert first == second
```

- [ ] **Step 2: 运行测试并确认失败**

Run:

```powershell
python -m pytest tests/monitoring/test_filter_service.py -v
```

Expected: FAIL，提示 `monitoring.services.filter_service` 不存在。

- [ ] **Step 3: 定义统一采集结构**

创建 `monitoring/schemas/monitoring.py`：

```python
from dataclasses import dataclass, field
from datetime import datetime


@dataclass(slots=True)
class CollectedItem:
    title: str
    summary: str
    platform: str
    publish_url: str
    publish_time: str = ""
    collected_at: datetime = field(default_factory=datetime.now)
```

- [ ] **Step 4: 定义默认配置**

创建 `monitoring/config/defaults.py`：

```python
DEFAULT_KEYWORDS = [
    "台风", "暴雨", "雷暴", "洪水", "内涝", "高温", "寒潮",
    "暴雪", "冰雹", "大风", "沙尘", "干旱", "气象预警", "极端天气",
]

DEFAULT_SOURCES = ["baidu", "toutiao", "thepaper", "cma", "weather_cn"]
REQUEST_TIMEOUT_SECONDS = 10.0
REQUEST_HEADERS = {
    "User-Agent": "WeatherRumorMonitor/1.0 local-competition-demo"
}
```

- [ ] **Step 5: 实现关键词匹配和 SHA-256 指纹**

创建 `monitoring/services/filter_service.py`：

```python
import hashlib
import re


def normalize_title(title: str) -> str:
    return re.sub(r"[\W_]+", "", title.lower(), flags=re.UNICODE)


def build_fingerprint(title: str) -> str:
    normalized = normalize_title(title)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def match_keywords(title: str, summary: str, keywords: list[str]) -> list[str]:
    text = f"{title}\n{summary}".lower()
    return [keyword for keyword in keywords if keyword.lower() in text]
```

- [ ] **Step 6: 运行筛选测试**

Run:

```powershell
python -m pytest tests/monitoring/test_filter_service.py -v
```

Expected: 2 tests PASS。

- [ ] **Step 7: 提交（仅 Git 可用时）**

```powershell
git add monitoring tests/monitoring/test_filter_service.py
git commit -m "feat: add monitoring schemas and weather filtering"
```

## Task 4：实现独立平台采集器

**Files:**
- Create: `monitoring/collectors/base.py`
- Create: `monitoring/collectors/baidu.py`
- Create: `monitoring/collectors/toutiao.py`
- Create: `monitoring/collectors/thepaper.py`
- Create: `monitoring/collectors/cma.py`
- Create: `monitoring/collectors/weather_cn.py`
- Create: `monitoring/collectors/registry.py`
- Create: `tests/fixtures/monitoring/baidu.html`
- Create: `tests/fixtures/monitoring/toutiao.html`
- Create: `tests/fixtures/monitoring/thepaper.html`
- Create: `tests/fixtures/monitoring/cma.html`
- Create: `tests/fixtures/monitoring/weather_cn.html`
- Test: `tests/monitoring/test_collectors.py`

- [ ] **Step 1: 保存五个平台最小 HTML 样本**

每个样本只保留一个列表项，且包含标题、链接、摘要或发布时间。例如 `tests/fixtures/monitoring/cma.html`：

```html
<ul class="news-list">
  <li>
    <a href="/2026/06/22/article.html">中央气象台发布暴雨预警</a>
    <span class="date">2026-06-22</span>
    <p>部分地区将出现强降雨天气。</p>
  </li>
</ul>
```

其他四个文件使用各自目标页面当前结构的最小脱敏片段；测试选择器必须与保存样本一致。

- [ ] **Step 2: 写采集器契约失败测试**

创建 `tests/monitoring/test_collectors.py`：

```python
from pathlib import Path

import pytest

from monitoring.collectors.registry import COLLECTORS


FIXTURE_DIR = Path(__file__).parents[1] / "fixtures" / "monitoring"


@pytest.mark.parametrize(
    ("source", "expected_platform"),
    [
        ("baidu", "百度热搜"),
        ("toutiao", "今日头条"),
        ("thepaper", "澎湃新闻"),
        ("cma", "中国气象局"),
        ("weather_cn", "中国天气网"),
    ],
)
def test_each_collector_parses_saved_html(source, expected_platform):
    html = (FIXTURE_DIR / f"{source}.html").read_text(encoding="utf-8")
    items = COLLECTORS[source].parse(html)
    assert len(items) >= 1
    assert items[0].platform == expected_platform
    assert items[0].title
    assert items[0].publish_url.startswith("http")
```

- [ ] **Step 3: 运行测试并确认失败**

Run:

```powershell
python -m pytest tests/monitoring/test_collectors.py -v
```

Expected: FAIL，提示采集器注册表不存在。

- [ ] **Step 4: 实现采集器基类**

创建 `monitoring/collectors/base.py`：

```python
from abc import ABC, abstractmethod

import httpx

from monitoring.config.defaults import REQUEST_HEADERS, REQUEST_TIMEOUT_SECONDS
from monitoring.schemas.monitoring import CollectedItem


class CollectorError(RuntimeError):
    pass


class BaseCollector(ABC):
    source: str
    platform: str
    url: str

    async def collect(self) -> list[CollectedItem]:
        try:
            async with httpx.AsyncClient(
                timeout=REQUEST_TIMEOUT_SECONDS,
                headers=REQUEST_HEADERS,
                follow_redirects=True,
            ) as client:
                response = await client.get(self.url)
                response.raise_for_status()
                return self.parse(response.text)
        except (httpx.HTTPError, ValueError) as exc:
            raise CollectorError(f"{self.platform}采集失败: {exc}") from exc

    @abstractmethod
    def parse(self, html: str) -> list[CollectedItem]:
        raise NotImplementedError
```

- [ ] **Step 5: 分别实现五个解析器**

每个解析器只负责自己的页面结构，使用 `BeautifulSoup` 和 `urljoin`，并过滤空标题。统一返回 `CollectedItem`。示例骨架：

```python
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from monitoring.collectors.base import BaseCollector
from monitoring.schemas.monitoring import CollectedItem


class CmaCollector(BaseCollector):
    source = "cma"
    platform = "中国气象局"
    url = "https://www.cma.gov.cn/"

    def parse(self, html: str) -> list[CollectedItem]:
        soup = BeautifulSoup(html, "html.parser")
        items = []
        for node in soup.select(".news-list li"):
            link = node.select_one("a")
            if not link or not link.get_text(strip=True):
                continue
            summary = node.select_one("p")
            publish_time = node.select_one(".date")
            items.append(CollectedItem(
                title=link.get_text(" ", strip=True),
                summary=summary.get_text(" ", strip=True) if summary else "",
                platform=self.platform,
                publish_url=urljoin(self.url, link.get("href", "")),
                publish_time=publish_time.get_text(strip=True) if publish_time else "",
            ))
        return items
```

为另外四个平台实现同样接口，不共享平台选择器。

- [ ] **Step 6: 建立注册表**

创建 `monitoring/collectors/registry.py`：

```python
from monitoring.collectors.baidu import BaiduCollector
from monitoring.collectors.cma import CmaCollector
from monitoring.collectors.thepaper import ThePaperCollector
from monitoring.collectors.toutiao import ToutiaoCollector
from monitoring.collectors.weather_cn import WeatherCnCollector


COLLECTORS = {
    "baidu": BaiduCollector(),
    "toutiao": ToutiaoCollector(),
    "thepaper": ThePaperCollector(),
    "cma": CmaCollector(),
    "weather_cn": WeatherCnCollector(),
}
```

- [ ] **Step 7: 运行解析器测试**

Run:

```powershell
python -m pytest tests/monitoring/test_collectors.py -v
```

Expected: 5 tests PASS。

- [ ] **Step 8: 执行非阻塞实时冒烟测试**

为每个采集器执行一次 `collect()`。成功时确认返回结构；失败时确认抛出 `CollectorError`，不把实时失败作为单元测试失败。

Run:

```powershell
python -c "import asyncio; from monitoring.collectors.registry import COLLECTORS; async def main():`n for key, collector in COLLECTORS.items():`n  try: print(key, len(await collector.collect()))`n  except Exception as exc: print(key, type(exc).__name__, str(exc))`nasyncio.run(main())"
```

Expected: 每个平台输出条目数或可读失败原因，进程正常结束。

- [ ] **Step 9: 提交（仅 Git 可用时）**

```powershell
git add monitoring/collectors tests/fixtures/monitoring tests/monitoring/test_collectors.py
git commit -m "feat: add isolated news collectors"
```

## Task 5：实现仓储层和网络记录序列化

**Files:**
- Create: `monitoring/repositories/record_repository.py`
- Create: `monitoring/repositories/keyword_repository.py`
- Create: `monitoring/repositories/setting_repository.py`
- Modify: `tests/monitoring/test_repositories.py`

- [ ] **Step 1: 增加仓储失败测试**

向 `tests/monitoring/test_repositories.py` 增加：

```python
from monitoring.repositories.keyword_repository import KeywordRepository
from monitoring.repositories.record_repository import RecordRepository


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
```

- [ ] **Step 2: 运行测试并确认失败**

Run:

```powershell
python -m pytest tests/monitoring/test_repositories.py -v
```

Expected: FAIL，提示仓储模块不存在。

- [ ] **Step 3: 实现三个仓储**

`RecordRepository` 提供：

```python
exists(publish_url: str, fingerprint: str) -> bool
create_network_record(...) -> Record
list_records(platform=None, category=None, keyword=None, data_status=None, page=1, page_size=20)
get(record_id: int) -> Record | None
latest_cached(limit: int = 50) -> list[Record]
```

JSON 字段使用 `json.dumps(..., ensure_ascii=False)` 保存，读取时统一解码。

`KeywordRepository` 提供：

```python
list_all()
enabled_values() -> list[str]
create(keyword: str)
update(keyword_id: int, keyword: str, enabled: int)
delete(keyword_id: int)
```

`SettingRepository` 提供：

```python
get_or_create() -> MonitorSetting
update(interval_minutes: int, enabled_sources: list[str], scheduler_enabled: int)
update_run(status: str, message: str, run_at: datetime)
```

采集周期验证范围为 5 至 1440 分钟，启用平台必须属于 `DEFAULT_SOURCES`。

- [ ] **Step 4: 运行仓储测试**

Run:

```powershell
python -m pytest tests/monitoring/test_repositories.py -v
```

Expected: 全部 PASS。

- [ ] **Step 5: 提交（仅 Git 可用时）**

```powershell
git add monitoring/repositories tests/monitoring/test_repositories.py
git commit -m "feat: add monitoring repositories"
```

## Task 6：实现模型复用和完整采集编排

**Files:**
- Create: `monitoring/services/detection_service.py`
- Create: `monitoring/services/cache_service.py`
- Create: `monitoring/services/crawler_service.py`
- Create: `monitoring/demo_data/historical_cases.json`
- Test: `tests/monitoring/test_crawler_service.py`

- [ ] **Step 1: 写采集编排失败测试**

创建 `tests/monitoring/test_crawler_service.py`，用假采集器和假模型避免加载 1GB 模型：

```python
import pytest

from monitoring.schemas.monitoring import CollectedItem
from monitoring.services.crawler_service import CrawlerService


class GoodCollector:
    async def collect(self):
        return [
            CollectedItem(
                title="台风可能登陆",
                summary="部分地区有暴雨",
                platform="测试平台",
                publish_url="https://example.com/weather",
            ),
            CollectedItem(
                title="球队获得冠军",
                summary="体育新闻",
                platform="测试平台",
                publish_url="https://example.com/sport",
            ),
        ]


class BrokenCollector:
    async def collect(self):
        raise RuntimeError("blocked")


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
        )
        result = await service.run(
            enabled_sources=["good", "bad"],
            keywords=["台风", "暴雨"],
        )
        assert result.saved_count == 1
        assert result.failed_sources == ["bad"]
```

- [ ] **Step 2: 运行测试并确认失败**

Run:

```powershell
python -m pytest tests/monitoring/test_crawler_service.py -v
```

Expected: FAIL，提示 `CrawlerService` 不存在。

- [ ] **Step 3: 实现检测服务**

创建 `monitoring/services/detection_service.py`：

```python
from app import get_risk_level
from rumor_model import predict_rumor


def detect_text(text: str):
    label, confidence, all_confidences = predict_rumor(text)
    return label, confidence, all_confidences, get_risk_level(confidence)
```

执行时若出现循环导入，将 `get_risk_level` 从 `app.py` 移入 `rumor_model.py` 或独立 `risk.py`，并让手动接口和监测服务共同导入该函数。

- [ ] **Step 4: 创建明确标注的演示数据**

创建 `monitoring/demo_data/historical_cases.json`：

```json
[
  {
    "title": "历史演示案例：网传某地将出现极端暴雨",
    "summary": "该内容用于断网比赛演示，不代表当前实时新闻。",
    "platform": "历史演示数据",
    "publish_url": "",
    "publish_time": "",
    "data_status": "demo"
  }
]
```

- [ ] **Step 5: 实现缓存回退**

`CacheService` 按顺序返回：

1. 本轮实时记录；
2. 数据库最近网络记录，并在响应层标记 `cache`；
3. `historical_cases.json`，标记 `demo`。

缓存回退只影响展示，不把已有实时数据库记录永久改写为 `cache`。

- [ ] **Step 6: 实现采集编排**

`CrawlerService.run()` 必须：

1. 顺序或低并发执行启用采集器；
2. 捕获单个平台异常并记录平台名；
3. 用标题和摘要匹配关键词；
4. 无命中时跳过模型；
5. 按 URL 和标题指纹去重；
6. 将 `title + "\n" + summary` 送入检测器；
7. 保存模型分类、置信度、五类概率和现有风险等级；
8. 返回 `collected_count`、`matched_count`、`saved_count`、`failed_sources` 和消息。

定义返回结构：

```python
@dataclass(slots=True)
class CollectionResult:
    collected_count: int
    matched_count: int
    saved_count: int
    failed_sources: list[str]
    message: str
```

- [ ] **Step 7: 运行编排测试**

Run:

```powershell
python -m pytest tests/monitoring/test_crawler_service.py -v
```

Expected: PASS。

- [ ] **Step 8: 提交（仅 Git 可用时）**

```powershell
git add monitoring/services monitoring/demo_data tests/monitoring/test_crawler_service.py
git commit -m "feat: add weather monitoring pipeline and fallback"
```

## Task 7：实现可配置调度和防重入

**Files:**
- Create: `monitoring/services/scheduler_service.py`
- Test: `tests/monitoring/test_scheduler_service.py`

- [ ] **Step 1: 写防重入失败测试**

创建 `tests/monitoring/test_scheduler_service.py`：

```python
import asyncio

import pytest

from monitoring.services.scheduler_service import MonitoringScheduler


@pytest.mark.asyncio
async def test_scheduler_rejects_overlapping_runs():
    started = asyncio.Event()
    release = asyncio.Event()

    async def slow_job():
        started.set()
        await release.wait()
        return "done"

    scheduler = MonitoringScheduler(job=slow_job)
    first = asyncio.create_task(scheduler.run_now())
    await started.wait()
    second = await scheduler.run_now()
    release.set()
    await first

    assert second["started"] is False
    assert second["message"] == "采集任务正在运行"
```

- [ ] **Step 2: 运行测试并确认失败**

Run:

```powershell
python -m pytest tests/monitoring/test_scheduler_service.py -v
```

Expected: FAIL，提示 `MonitoringScheduler` 不存在。

- [ ] **Step 3: 实现调度器**

使用 `AsyncIOScheduler` 和 `asyncio.Lock`。公开方法：

```python
start(interval_minutes: int, enabled: bool) -> None
reschedule(interval_minutes: int, enabled: bool) -> None
run_now() -> dict
shutdown() -> None
is_running() -> bool
```

固定 job id 使用 `"network-monitoring"`，`max_instances=1`，`coalesce=True`。

- [ ] **Step 4: 运行调度测试**

Run:

```powershell
python -m pytest tests/monitoring/test_scheduler_service.py -v
```

Expected: PASS。

- [ ] **Step 5: 提交（仅 Git 可用时）**

```powershell
git add monitoring/services/scheduler_service.py tests/monitoring/test_scheduler_service.py
git commit -m "feat: add configurable monitoring scheduler"
```

## Task 8：实现监测 API 并接入 FastAPI

**Files:**
- Create: `monitoring/routes/monitoring.py`
- Modify: `app.py`
- Test: `tests/monitoring/test_routes.py`

- [ ] **Step 1: 写路由失败测试**

创建 `tests/monitoring/test_routes.py`，使用 FastAPI `TestClient` 和依赖替换：

```python
from fastapi.testclient import TestClient

from app import app


def test_monitoring_status_is_readable():
    client = TestClient(app)
    response = client.get("/api/monitoring/status")
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_collect_requires_local_admin_header():
    client = TestClient(app)
    response = client.post("/api/monitoring/collect")
    assert response.status_code == 403
```

- [ ] **Step 2: 运行测试并确认失败**

Run:

```powershell
python -m pytest tests/monitoring/test_routes.py -v
```

Expected: FAIL，监测路由返回 404。

- [ ] **Step 3: 实现管理请求保护**

在监测路由中使用：

```python
from fastapi import Header, HTTPException


def require_local_admin(x_admin: str = Header(default="0")):
    if x_admin != "1":
        raise HTTPException(status_code=403, detail="仅管理员可执行此操作")
```

仅 `collect`、关键词写操作和设置写操作使用该依赖。读取记录、状态、关键词和设置保持登录后前端可访问，与现有项目模式一致。

- [ ] **Step 4: 实现监测路由**

提供以下接口并返回统一 `{success, data, message}` 结构：

```text
GET    /api/monitoring/records
GET    /api/monitoring/records/{id}
POST   /api/monitoring/collect
GET    /api/monitoring/status
GET    /api/monitoring/keywords
POST   /api/monitoring/keywords
PUT    /api/monitoring/keywords/{id}
DELETE /api/monitoring/keywords/{id}
GET    /api/monitoring/settings
PUT    /api/monitoring/settings
```

记录列表支持 `page`、`page_size`、`platform`、`category`、`keyword` 和 `data_status` 查询参数，`page_size` 最大 100。

- [ ] **Step 5: 在应用生命周期注册路由和调度器**

在 `app.py`：

```python
from monitoring.routes.monitoring import router as monitoring_router

app.include_router(monitoring_router, prefix="/api/monitoring", tags=["monitoring"])
```

在 lifespan 中：

1. 初始化数据库和模型；
2. 读取设置；
3. 启动调度器；
4. `yield`；
5. 关闭调度器。

调度任务调用服务层，不把采集逻辑写进 `app.py`。

- [ ] **Step 6: 运行路由测试**

Run:

```powershell
python -m pytest tests/monitoring/test_routes.py -v
```

Expected: 全部 PASS。

- [ ] **Step 7: 运行完整后端测试**

Run:

```powershell
python -m pytest tests/monitoring -v
```

Expected: 全部 PASS。

- [ ] **Step 8: 提交（仅 Git 可用时）**

```powershell
git add monitoring/routes app.py tests/monitoring/test_routes.py
git commit -m "feat: expose monitoring APIs"
```

## Task 9：实现前端监测 API 和首页面板

**Files:**
- Create: `frontend/src/api/monitoring.js`
- Create: `frontend/src/components/monitoring/MonitoringStatus.vue`
- Create: `frontend/src/components/monitoring/MonitoringFilters.vue`
- Create: `frontend/src/components/monitoring/MonitoringList.vue`
- Create: `frontend/src/components/monitoring/MonitoringPanel.vue`
- Create: `frontend/src/components/monitoring/__tests__/MonitoringPanel.spec.js`
- Modify: `frontend/src/views/Home.vue`

- [ ] **Step 1: 写面板失败测试**

创建 `MonitoringPanel.spec.js`，mock API 后验证所有记录均展示，包括非谣言：

```javascript
import { mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import MonitoringPanel from '../MonitoringPanel.vue'

vi.mock('../../../api/monitoring', () => ({
  getMonitoringRecordsApi: vi.fn().mockResolvedValue({
    data: {
      success: true,
      data: {
        items: [
          { id: 1, title: '气象局发布暴雨预警', category: '非谣言', confidence: 0.92 },
          { id: 2, title: '网传超级台风来袭', category: '夸大型谣言', confidence: 0.81 }
        ],
        total: 2
      }
    }
  }),
  getMonitoringStatusApi: vi.fn().mockResolvedValue({
    data: { success: true, data: { running: false, data_status: 'realtime' } }
  })
}))

describe('MonitoringPanel', () => {
  it('shows safe and suspected rumor records', async () => {
    const wrapper = mount(MonitoringPanel, {
      global: { stubs: ['el-button', 'el-tag', 'el-select', 'el-option', 'el-pagination'] }
    })
    await Promise.resolve()
    await Promise.resolve()
    expect(wrapper.text()).toContain('气象局发布暴雨预警')
    expect(wrapper.text()).toContain('网传超级台风来袭')
  })
})
```

- [ ] **Step 2: 运行测试并确认失败**

Run:

```powershell
npm test -- MonitoringPanel
```

Workdir: `D:\Project\rumor-detect\frontend`

Expected: FAIL，组件或 API 模块不存在。

- [ ] **Step 3: 实现监测 API**

创建 `frontend/src/api/monitoring.js`：

```javascript
import api from './index'

const adminHeaders = () => ({
  headers: { 'X-Admin': localStorage.getItem('isAdmin') || '0' }
})

export const getMonitoringRecordsApi = (params) => api.get('/monitoring/records', { params })
export const getMonitoringRecordApi = (id) => api.get(`/monitoring/records/${id}`)
export const getMonitoringStatusApi = () => api.get('/monitoring/status')
export const collectNowApi = () => api.post('/monitoring/collect', {}, adminHeaders())
export const getMonitoringKeywordsApi = () => api.get('/monitoring/keywords')
export const addMonitoringKeywordApi = (data) => api.post('/monitoring/keywords', data, adminHeaders())
export const updateMonitoringKeywordApi = (id, data) => api.put(`/monitoring/keywords/${id}`, data, adminHeaders())
export const deleteMonitoringKeywordApi = (id) => api.delete(`/monitoring/keywords/${id}`, adminHeaders())
export const getMonitoringSettingsApi = () => api.get('/monitoring/settings')
export const updateMonitoringSettingsApi = (data) => api.put('/monitoring/settings', data, adminHeaders())
```

- [ ] **Step 4: 实现状态、筛选和列表组件**

组件职责：

- `MonitoringStatus.vue`：运行状态、最近时间、成功/失败来源、实时/缓存/演示标签；管理员显示“立即采集”。
- `MonitoringFilters.vue`：平台、分类、关键词、数据状态筛选，变化时发出 `change`。
- `MonitoringList.vue`：展示标题、摘要、来源、发布时间、关键词、分类、置信度和数据状态；点击发出 `open`。
- `MonitoringPanel.vue`：加载状态和分页记录，组合上述组件，不包含平台解析逻辑。

分类颜色映射与 `Result.vue` 保持一致：

```javascript
const categoryType = {
  '非谣言': 'success',
  '虚构型谣言': 'danger',
  '夸大型谣言': 'warning',
  '误导型谣言': 'primary',
  '伪科学型谣言': 'info'
}
```

- [ ] **Step 5: 将首页改为两个标签页**

在 `Home.vue` 主内容中使用：

```vue
<el-tabs v-model="activeTab" class="home-tabs">
  <el-tab-pane label="手动检测" name="manual">
    <!-- 原有输入区与科普区完整保留 -->
  </el-tab-pane>
  <el-tab-pane label="网络监测" name="monitoring">
    <MonitoringPanel />
  </el-tab-pane>
</el-tabs>
```

新增：

```javascript
import MonitoringPanel from '../components/monitoring/MonitoringPanel.vue'
const activeTab = ref('manual')
```

保持现有 `.main-content`、白色卡片、紫色渐变和响应式风格。

- [ ] **Step 6: 运行前端测试**

Run:

```powershell
npm test -- MonitoringPanel
```

Expected: PASS。

- [ ] **Step 7: 构建前端**

Run:

```powershell
npm run build
```

Expected: Vite 构建成功。

- [ ] **Step 8: 提交（仅 Git 可用时）**

```powershell
git add frontend/src/api/monitoring.js frontend/src/components/monitoring frontend/src/views/Home.vue
git commit -m "feat: add homepage network monitoring tab"
```

## Task 10：复用结果页展示网络记录

**Files:**
- Modify: `frontend/src/components/monitoring/MonitoringPanel.vue`
- Modify: `frontend/src/views/Result.vue`
- Modify: `frontend/src/api/index.js`

- [ ] **Step 1: 增加记录跳转行为测试**

在 `MonitoringPanel.spec.js` 中 mock router，点击记录后断言：

```javascript
expect(localStorage.getItem('predictResult')).toContain('"record_source":"network"')
expect(push).toHaveBeenCalledWith('/result')
```

网络结果对象必须包含：

```javascript
{
  id,
  text,
  title,
  category,
  confidence,
  risk_level,
  all_confidences,
  record_source: 'network',
  publish_platform,
  publish_time,
  publish_url,
  data_status
}
```

- [ ] **Step 2: 运行测试并确认失败**

Run:

```powershell
npm test -- MonitoringPanel
```

Expected: FAIL，尚未写入 `predictResult` 或跳转。

- [ ] **Step 3: 实现网络记录详情跳转**

`MonitoringPanel.vue` 点击记录时先调用 `getMonitoringRecordApi(id)`，将后端返回映射为现有 `predictResult`，写入 localStorage，然后跳转 `/result`。

- [ ] **Step 4: 扩展结果页元数据**

`Result.vue` 在 `result.record_source === 'network'` 时显示：

```vue
<div class="source-meta">
  <span>来源：{{ result.publish_platform }}</span>
  <span v-if="result.publish_time">发布时间：{{ result.publish_time }}</span>
  <el-tag>{{ dataStatusLabel }}</el-tag>
  <a
    v-if="result.publish_url"
    :href="result.publish_url"
    target="_blank"
    rel="noopener noreferrer"
  >查看原文</a>
</div>
```

保留现有分类、置信度、五类概率和治理策略调用。手动检测结果不显示来源区。

- [ ] **Step 5: 运行测试和构建**

Run:

```powershell
npm test
npm run build
```

Expected: 全部测试 PASS，构建成功。

- [ ] **Step 6: 提交（仅 Git 可用时）**

```powershell
git add frontend/src/components/monitoring/MonitoringPanel.vue frontend/src/views/Result.vue frontend/src/api/index.js
git commit -m "feat: reuse result view for monitored news"
```

## Task 11：实现管理员监测设置和关键词管理

**Files:**
- Create: `frontend/src/components/monitoring/MonitoringSettings.vue`
- Create: `frontend/src/components/monitoring/KeywordManager.vue`
- Modify: `frontend/src/views/Admin.vue`

- [ ] **Step 1: 为设置组件写失败测试**

创建 `frontend/src/components/monitoring/__tests__/MonitoringSettings.spec.js`：

```javascript
import { mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import MonitoringSettings from '../MonitoringSettings.vue'

vi.mock('../../../api/monitoring', () => ({
  getMonitoringSettingsApi: vi.fn().mockResolvedValue({
    data: {
      success: true,
      data: {
        interval_minutes: 30,
        enabled_sources: ['cma', 'weather_cn'],
        scheduler_enabled: 1
      }
    }
  }),
  updateMonitoringSettingsApi: vi.fn()
}))

describe('MonitoringSettings', () => {
  it('loads the configured interval', async () => {
    const wrapper = mount(MonitoringSettings, {
      global: { stubs: ['el-form', 'el-form-item', 'el-input-number', 'el-checkbox-group', 'el-checkbox', 'el-switch', 'el-button'] }
    })
    await Promise.resolve()
    await Promise.resolve()
    expect(wrapper.text()).toContain('30')
  })
})
```

- [ ] **Step 2: 运行测试并确认失败**

Run:

```powershell
npm test -- MonitoringSettings
```

Expected: FAIL，组件不存在。

- [ ] **Step 3: 实现设置组件**

`MonitoringSettings.vue` 提供：

- 5–1440 分钟采集周期。
- 定时采集开关。
- 百度、头条、澎湃、中国气象局、中国天气网启停。
- 保存按钮。
- 最近执行时间和状态。

保存成功后调用状态接口刷新。

- [ ] **Step 4: 实现关键词组件**

`KeywordManager.vue` 提供：

- 关键词列表。
- 新增关键词。
- 启停关键词。
- 删除关键词二次确认。
- 去除输入首尾空格，禁止空字符串。

- [ ] **Step 5: 接入管理员侧栏**

在 `Admin.vue` 增加 `monitoring` 菜单。内容区使用独立组件：

```vue
<div v-if="activeMenu === 'monitoring'" class="monitoring-management">
  <MonitoringSettings />
  <KeywordManager />
</div>
```

不把设置请求和关键词 CRUD 逻辑直接写入 `Admin.vue`。

- [ ] **Step 6: 运行前端测试和构建**

Run:

```powershell
npm test
npm run build
```

Expected: 全部 PASS，构建成功。

- [ ] **Step 7: 提交（仅 Git 可用时）**

```powershell
git add frontend/src/components/monitoring frontend/src/views/Admin.vue
git commit -m "feat: add monitoring administration"
```

## Task 12：系统联调、缓存兜底和比赛验收

**Files:**
- Modify only if verification exposes defects in files created above.

- [ ] **Step 1: 运行完整自动化测试**

Run:

```powershell
python -m pytest tests/monitoring -v
```

Expected: 全部后端监测测试 PASS。

Run:

```powershell
npm test
npm run build
```

Workdir: `D:\Project\rumor-detect\frontend`

Expected: 全部前端测试 PASS，构建成功。

- [ ] **Step 2: 启动后端**

Run:

```powershell
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Expected: 数据库和模型加载成功，服务监听 `http://127.0.0.1:8000`。

- [ ] **Step 3: 验证监测状态和立即采集**

Run:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/monitoring/status
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/monitoring/collect -Method Post -Headers @{"X-Admin"="1"}
```

Expected: 状态接口成功；采集接口返回启动成功或“任务正在运行”，不能出现未处理的 500。

- [ ] **Step 4: 验证首页正常网络流程**

在浏览器中：

1. 登录普通用户；
2. 打开首页；
3. 确认“手动检测”保持原功能；
4. 切换“网络监测”；
5. 确认列表包含非谣言和疑似谣言记录；
6. 使用平台、分类和关键词筛选；
7. 点击记录进入结果页；
8. 确认分类、置信度、五类概率、治理策略、来源和原文链接均显示。

- [ ] **Step 5: 验证管理员流程**

在管理员后台：

1. 修改采集周期并保存；
2. 停用一个平台并确认设置持久化；
3. 新增一个关键词并确认列表出现；
4. 点击“立即采集”；
5. 确认最近运行时间和状态更新。

- [ ] **Step 6: 验证单平台失败**

临时在测试环境将一个采集器 URL 指向不可达地址，然后执行立即采集。

Expected:

- 该平台出现在失败来源中；
- 其他平台继续处理；
- 首页仍可展示成功来源记录；
- 恢复原 URL 后无需修改其他模块。

- [ ] **Step 7: 验证断网缓存和演示数据**

先完成一次成功采集，再断开网络或让全部采集器抛出 `CollectorError`：

- 有数据库记录时，监测页显示缓存标识；
- 清空测试环境网络记录后再次失败，显示历史演示数据；
- 历史案例必须明确显示“演示数据”，不得显示为实时。

- [ ] **Step 8: 验证手动检测回归**

分别执行：

- 手动输入文字并识别；
- 上传图片 OCR 后识别；
- 进入结果页生成治理策略；
- 返回首页。

Expected: 行为与改造前一致。

- [ ] **Step 9: 最终提交（仅 Git 可用时）**

```powershell
git add .
git commit -m "feat: complete realtime weather rumor monitoring"
```

## 完成标准

- 五个平台各自拥有独立采集器和保存样本测试。
- 只有命中管理员关键词的新闻进入现有模型。
- 网络记录复用现有分类、置信度、五类概率、风险等级和治理策略。
- 首页使用“手动检测 / 网络监测”标签页，页面视觉风格保持一致。
- 管理员可配置周期、平台和关键词，并可立即采集。
- 单平台失败不影响其他平台。
- 断网时依次回退到缓存和明确标注的历史演示数据。
- 手动文字与图片检测无回归。
- 后端测试、前端测试和前端构建全部通过。
