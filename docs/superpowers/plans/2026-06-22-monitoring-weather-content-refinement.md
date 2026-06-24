# 网络监测气象内容精筛与豆包核查 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将网络监测改为只检测可核验的气象陈述，抓取新闻正文后优先使用现有豆包联网官方核查，未检索到官方发布时才调用现有 BERT + Attention 模型。

**Architecture:** 在现有 `monitoring/` 包中新增严格气象相关性服务和正文抓取服务；采集编排通过依赖注入调用豆包核查与模型检测，并明确区分官方命中、正常未命中和接口失败。数据库仅补充正文状态、核查状态及官方来源字段，前端按核查状态跳转到现有绿色非谣言页或模型结果页。

**Tech Stack:** Python 3.10、FastAPI、SQLAlchemy、MySQL、httpx、BeautifulSoup4、pytest、Vue 3 全局构建、Element Plus。

---

## 文件变更

### 新增

- `monitoring/services/weather_relevance_service.py`：严格气象陈述筛选。
- `monitoring/services/article_service.py`：新闻详情页正文与发布时间提取。
- `tests/monitoring/test_weather_relevance_service.py`
- `tests/monitoring/test_article_service.py`

### 修改

- `database.py`：增加正文与豆包核查必要字段及幂等迁移。
- `monitoring/schemas/monitoring.py`：补充正文提取结果和采集条目正文选择器。
- `monitoring/repositories/record_repository.py`：保存和序列化核查字段。
- `monitoring/services/crawler_service.py`：严格筛选、正文抓取、豆包优先分支。
- `monitoring/runtime.py`：注入现有 `verify_official_publish`。
- `monitoring/collectors/*.py`：按平台提供正文容器选择器。
- `monitoring/routes/monitoring.py`：增加失败记录重新核查接口。
- `frontend/monitoring/monitoring.js`：显示核查状态并选择详情页。
- `frontend/monitoring/monitoring.css`：新增状态样式。
- `monitoring/README.md`：更新维护和数据存储说明。
- `tests/monitoring/test_crawler_service.py`
- `tests/monitoring/test_repositories.py`
- `tests/monitoring/test_routes.py`

## Task 1：实现严格气象陈述筛选

**Files:**
- Create: `monitoring/services/weather_relevance_service.py`
- Create: `tests/monitoring/test_weather_relevance_service.py`

- [ ] **Step 1: 写失败测试**

```python
from monitoring.services.weather_relevance_service import is_weather_claim


def test_accepts_weather_warning():
    text = "海南省气象台发布海上雷雨大风黄色预警，风力达7至9级"
    assert is_weather_claim(text) is True


def test_accepts_weather_science_claim():
    assert is_weather_claim("人工增雨会造成长期干旱并破坏大气层") is True


def test_rejects_health_story_using_temperature_word():
    text = "男子没开空调在高温室内工作导致肾功能受损并住院治疗"
    assert is_weather_claim(text) is False


def test_rejects_sports_story():
    assert is_weather_claim("暴雨中球队坚持比赛并获得冠军") is False
```

- [ ] **Step 2: 验证测试失败**

Run:

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring\test_weather_relevance_service.py -v
```

Expected: FAIL，模块不存在。

- [ ] **Step 3: 实现最小规则服务**

实现三组常量：

```python
WEATHER_TERMS = {...}
CLAIM_TERMS = {...}
EXCLUDED_TOPICS = {...}
```

公开函数：

```python
def is_weather_claim(text: str) -> bool:
    normalized = text.strip().lower()
    has_weather = any(term in normalized for term in WEATHER_TERMS)
    has_claim = any(term in normalized for term in CLAIM_TERMS)
    has_excluded = any(term in normalized for term in EXCLUDED_TOPICS)
    has_strong_weather_structure = any(term in normalized for term in STRONG_WEATHER_STRUCTURES)
    return has_weather and has_claim and (not has_excluded or has_strong_weather_structure)
```

`STRONG_WEATHER_STRUCTURES` 包含完整预警等级、风力、降水量、气象台发布和人工影响天气。

- [ ] **Step 4: 验证测试通过**

Run:

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring\test_weather_relevance_service.py -v
```

Expected: 4 tests PASS。

## Task 2：实现正文抓取与回退

**Files:**
- Modify: `monitoring/schemas/monitoring.py`
- Create: `monitoring/services/article_service.py`
- Create: `tests/monitoring/test_article_service.py`

- [ ] **Step 1: 写正文提取失败测试**

```python
import httpx
import pytest

from monitoring.schemas.monitoring import CollectedItem
from monitoring.services.article_service import ArticleService


def test_extracts_article_paragraphs_and_publish_time():
    html = """
    <article>
      <time>2026-05-19</time>
      <p>海南省气象台发布海上雷雨大风黄色预警。</p>
      <p>风力达7至9级并伴有强雷电。</p>
    </article>
    """
    result = ArticleService().parse(html, "article")
    assert "海南省气象台" in result.text
    assert result.publish_time == "2026-05-19"
    assert result.status == "success"


@pytest.mark.asyncio
async def test_fetch_failure_returns_title_and_summary():
    async def broken_fetcher(url):
        raise httpx.ConnectError("offline")

    item = CollectedItem(
        title="台风预警",
        summary="沿海风力增强",
        platform="测试",
        publish_url="https://example.com/1",
    )
    result = await ArticleService(fetcher=broken_fetcher).fetch(item)
    assert result.text == "台风预警\n沿海风力增强"
    assert result.status == "failed"
```

- [ ] **Step 2: 验证测试失败**

Run:

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring\test_article_service.py -v
```

Expected: FAIL，`ArticleService` 不存在。

- [ ] **Step 3: 补充数据结构**

在 `CollectedItem` 增加：

```python
article_selector: str = "article"
```

新增：

```python
@dataclass(slots=True)
class ArticleResult:
    text: str
    publish_time: str
    status: str
    message: str = ""
```

- [ ] **Step 4: 实现正文服务**

`ArticleService.fetch(item)` 使用 `httpx.AsyncClient` 获取页面。`parse()`：

- 优先使用平台传入的正文选择器。
- 找不到时尝试 `article`、`.article-content`、`.content`、`.detail-content`。
- 合并容器内非空 `<p>`。
- 从 `time`、`.date`、`.time` 获取发布时间。
- 正文少于 20 个字符视为失败。
- 失败时返回 `title + "\n" + summary`。

- [ ] **Step 5: 验证测试通过**

Run:

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring\test_article_service.py -v
```

Expected: 2 tests PASS。

## Task 3：扩展数据库和仓储字段

**Files:**
- Modify: `database.py`
- Modify: `monitoring/repositories/record_repository.py`
- Modify: `tests/monitoring/test_repositories.py`

- [ ] **Step 1: 增加失败测试**

创建网络记录时传入：

```python
article_status="failed",
verification_status="official",
official_publish_time="2026-05-19",
official_platform="国家应急广播",
official_url="https://www.cneb.gov.cn/example",
verification_message="正文获取失败，使用标题和摘要",
```

断言 `record_to_dict()` 返回相同值。

- [ ] **Step 2: 验证测试失败**

Run:

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring\test_repositories.py -v
```

Expected: FAIL，`create_network_record()` 不接受新字段。

- [ ] **Step 3: 增加数据库字段**

在 `Record` 和 `migrate_monitoring_schema()` 增加：

```python
article_status = Column(String(20), default="")
verification_status = Column(String(20), default="")
official_publish_time = Column(String(50), default="")
official_platform = Column(String(200), default="")
official_url = Column(String(500), default="")
verification_message = Column(Text, default="")
```

- [ ] **Step 4: 更新仓储序列化与保存**

`create_network_record()` 接收并保存六个新字段。`record_to_dict()` 返回六个字段。

- [ ] **Step 5: 验证仓储测试和真实迁移**

Run:

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring\test_repositories.py -v
D:\Miniconda3\envs\security\python.exe -c "from database import init_database; init_database(); init_database()"
```

Expected: 测试 PASS，两次迁移成功。

## Task 4：改造采集编排为豆包优先

**Files:**
- Modify: `monitoring/services/crawler_service.py`
- Modify: `tests/monitoring/test_crawler_service.py`

- [ ] **Step 1: 写三条豆包分支失败测试**

新增测试：

```python
@pytest.mark.asyncio
async def test_official_result_skips_model(...):
    verifier = AsyncMock(return_value={
        "found": True,
        "publish_time": "2026-05-19",
        "platform": "国家应急广播",
        "url": "https://www.cneb.gov.cn/example",
    })
    detector = Mock()
    ...
    detector.assert_not_called()
    assert saved.verification_status == "official"
    assert saved.confidence == 1.0


@pytest.mark.asyncio
async def test_not_found_calls_model(...):
    verifier = AsyncMock(return_value={"found": False})
    ...
    detector.assert_called_once()
    assert saved.verification_status == "model"


@pytest.mark.asyncio
async def test_verifier_failure_does_not_call_model(...):
    verifier = AsyncMock(side_effect=RuntimeError("timeout"))
    detector = Mock()
    ...
    detector.assert_not_called()
    assert saved.verification_status == "failed"
```

- [ ] **Step 2: 验证测试失败**

Run:

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring\test_crawler_service.py -v
```

Expected: FAIL，现有服务没有 `verifier` 和 `article_service`。

- [ ] **Step 3: 修改服务依赖**

构造函数改为：

```python
def __init__(
    self,
    *,
    session,
    collectors,
    detector=detect_text,
    verifier,
    article_service=None,
):
```

默认 `article_service` 使用 `ArticleService()`。

- [ ] **Step 4: 实现新流程**

每条采集内容：

1. 使用 `is_weather_claim(title + "\n" + summary)` 严格筛选。
2. 去重。
3. 抓取正文。
4. 使用正文再次确认气象主题；正文失败时保留标题摘要结果。
5. 调用 `await verifier(article.text)`。
6. `found=true`：保存非谣言、置信度 1.0、官方字段，不调用模型。
7. `found=false`：调用模型并保存 `verification_status=model`。
8. verifier 抛异常：保存 `verification_status=failed`，分类为“核查失败”，置信度 0，不调用模型。

- [ ] **Step 5: 验证编排测试通过**

Run:

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring\test_crawler_service.py -v
```

Expected: 全部 PASS。

## Task 5：接入运行时与平台正文选择器

**Files:**
- Modify: `monitoring/runtime.py`
- Modify: `monitoring/collectors/baidu.py`
- Modify: `monitoring/collectors/toutiao.py`
- Modify: `monitoring/collectors/thepaper.py`
- Modify: `monitoring/collectors/cma.py`
- Modify: `monitoring/collectors/weather_cn.py`
- Modify: `tests/monitoring/test_collectors.py`

- [ ] **Step 1: 增加采集器选择器测试**

对每个平台断言：

```python
assert items[0].article_selector
```

- [ ] **Step 2: 验证测试失败**

Run:

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring\test_collectors.py -v
```

Expected: FAIL，采集条目缺少正文选择器。

- [ ] **Step 3: 设置平台正文选择器**

每个采集器创建 `CollectedItem` 时传入可维护的 CSS 选择器，例如：

```python
article_selector=".article-content, article"
```

选择器仅属于对应平台文件。

- [ ] **Step 4: 运行时注入现有豆包函数**

在 `monitoring/runtime.py`：

```python
from doubao_api import verify_official_publish

CrawlerService(
    session=session,
    collectors=COLLECTORS,
    verifier=verify_official_publish,
)
```

- [ ] **Step 5: 验证采集器测试**

Run:

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring\test_collectors.py -v
```

Expected: 5 tests PASS。

## Task 6：前端核查状态与详情跳转

**Files:**
- Modify: `frontend/monitoring/monitoring.js`
- Modify: `frontend/monitoring/monitoring.css`

- [ ] **Step 1: 实现状态标签**

列表增加：

```javascript
const verificationLabel = value => ({
  official: '官方已核实',
  model: '模型检测',
  failed: '官方核查失败'
}[value] || '待核查')
```

正文失败时显示：

```text
正文获取失败，已使用标题和摘要检测
```

- [ ] **Step 2: 实现两种详情跳转**

`openRecord()`：

```javascript
if (detail.verification_status === 'official') {
  localStorage.setItem('notRumorInfo', JSON.stringify({
    text: detail.text,
    publish_time: detail.official_publish_time,
    platform: detail.official_platform,
    url: detail.official_url
  }))
  router.push('/not-rumor')
  return
}
```

`model` 记录继续写入 `predictResult` 并进入 `/result`。`failed` 记录提示“官方核查失败，请稍后重试”，不进入结果页。

- [ ] **Step 3: 验证 JavaScript**

Run:

```powershell
node --check frontend\monitoring\monitoring.js
npm.cmd run build
```

Expected: 语法检查和构建成功。

## Task 7：完整验证

**Files:**
- Modify only if verification exposes defects.

- [ ] **Step 1: 运行全部后端测试**

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring -q
```

Expected: 全部 PASS。

- [ ] **Step 2: 验证模型和编译**

```powershell
D:\Miniconda3\envs\security\python.exe -m py_compile app.py database.py monitoring\runtime.py monitoring\services\crawler_service.py
D:\Miniconda3\envs\security\python.exe -c "from rumor_model import predict_rumor; print(predict_rumor('人工增雨会造成长期干旱并破坏大气层')[:2])"
```

Expected: 编译成功，模型返回分类和置信度。

- [ ] **Step 3: 浏览器验收**

在隔离端口启动服务并验证：

1. “高温导致肾损伤”不出现在检测列表。
2. 人工增雨观点进入模型检测结果页。
3. 豆包命中官方预警后进入绿色非谣言页。
4. 绿色页显示官方发布时间、平台和网址。
5. 豆包失败记录显示失败状态，不调用模型。

- [ ] **Step 4: 更新维护文档**

在 `monitoring/README.md` 写明：

- 实时内容位于 `weather_rumor.identification_records`。
- 网页 HTML 不长期保存。
- 豆包命中、未命中、失败的分支含义。
- 严格筛选与正文抓取文件位置。
