# 网络监测模块维护说明

该目录独立承载新闻采集、关键词筛选、模型检测、缓存回退、定时调度和 API。

常见修改位置：

- 平台网页结构变化：修改 `collectors/` 中对应平台文件。
- 默认关键词或来源：修改 `config/defaults.py`。
- 关键词匹配和去重：修改 `services/filter_service.py`。
- 采集处理流程：修改 `services/crawler_service.py`。
- 定时任务：修改 `services/scheduler_service.py`。
- 数据库查询与保存：修改 `repositories/`。
- API：修改 `routes/monitoring.py`。
- 断网演示案例：修改 `demo_data/historical_cases.json`。

前端监测界面位于 `frontend/monitoring/`，首页和管理员后台仅在
`frontend/app.js` 中注册入口。

## 检测流程

1. `services/weather_relevance_service.py` 排除健康、体育、娱乐等气象延伸新闻。
2. `services/article_service.py` 抓取新闻正文；失败时使用标题和摘要。
3. 调用现有豆包联网核查：
   - 找到官方发布：保存为“非谣言”，进入绿色官方信息页。
   - 正常返回未找到：调用 BERT + Attention 模型分类。
   - 豆包接口失败：保存为“核查失败”，不调用模型。
4. 管理员可以在监测列表中点击失败记录重新核查。

## 数据存储

- 实时爬取与检测结果：MySQL `weather_rumor.identification_records`
- 关键词：`weather_rumor.monitor_keywords`
- 采集设置：`weather_rumor.monitor_settings`
- 断网演示数据：`monitoring/demo_data/historical_cases.json`
- 测试 HTML 样本：`tests/fixtures/monitoring/`

## 采集内容规则

- 仅保留采集时刻向前 72 小时内发布的内容。
- 无发布时间、时间无法解析、未来时间和超过 72 小时的内容直接丢弃。
- 从标题与正文中选择最相关的 1 至 2 句气象断言，最长 150 字。
- 豆包核查、分类模型、数据库保存和首页展示均使用该简短内容。
- `weibo_public` 仅尝试读取无需登录即可访问的微博公开搜索内容。
- 微博出现登录、验证码、403、418、429 或风控响应时立即停止该来源，
  不绕过平台限制，其余新闻来源继续采集。

## 多站点文章池

- `general_news_articles`：腾讯、新浪、网易、搜狐、凤凰网、中新网、
  央广网、光明网、人民网和新华网等公开新闻文章。
- `self_media_articles`：今日头条、百家号、搜狐号、网易号、腾讯内容
  开放平台和新浪看点等公开自媒体文章。
- `official_weather_articles`：中国气象局、中国天气网、联合辟谣平台、
  国家应急广播、应急管理部门和科普中国等权威内容。
- 每个分组设置固定搜索请求预算并轮换网站和气象主题，避免形成数百次
  全排列请求。达到候选数量上限后会提前停止。
- 权威域名发布的内容或正文中含权威原文链接时，直接按非谣言保存并
  展示该原文链接。

## 两级筛选与模型检测

1. 最近 72 小时内的气象文章先进入 `monitor_raw_items` 原始采集池。
2. 原始池执行 URL/标题指纹去重，并保存本地匹配关键词和可疑度。
3. 普通天气预报等低可疑内容标记为 `filtered`，不进入模型。
4. 高风险措辞和可疑断言达到本地阈值后标记为 `candidate`。
5. 仅 `www.cma.gov.cn` 和 `m.nmc.cn` 直接标记为权威非谣言。
6. 其他所有来源通过本地筛选后直接调用本地分类模型，不调用豆包。

原始池查询接口：`GET /api/monitoring/raw-items`。采集状态消息会显示
原始池新增数量、候选数量和最终检测结果数量。

## 用户批次与管理员历史

- 每次网络采集生成唯一 `batch_id`。
- 用户端 `GET /api/monitoring/records` 只返回最近一次采集批次的结果，
  因此新数据会替换页面上的上一次列表。
- 最近批次即使没有检测结果，也返回空列表，不展示旧批次或演示数据。
- 管理员后台 `/api/admin/records` 不按批次过滤，持续保留并展示全部
  历史识别记录。
- 数据库只增加批次字段，不物理删除历史记录。

系统不长期保存实时网页 HTML。

项目运行环境：

```powershell
D:\Miniconda3\envs\security\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

运行监测模块测试：

```powershell
D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring -q
```
