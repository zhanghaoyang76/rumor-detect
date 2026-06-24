# Recent Short Weibo Monitoring Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Only detect one or two concise weather-rumor sentences from public items published within the previous 72 hours, and add a best-effort public Weibo source without bypassing access controls.

**Architecture:** Add focused services for publication-time parsing and suspicious-sentence extraction, then call them from the existing crawler pipeline before Doubao/model detection. Add an isolated Weibo collector that reads publicly accessible mobile search responses, rate limits requests, retries transient failures, and stops cleanly on login or risk-control responses.

**Tech Stack:** Python 3.10, httpx, BeautifulSoup, FastAPI, SQLAlchemy, pytest.

---

### Task 1: Dynamic 72-hour filtering

**Files:**
- Create: `monitoring/services/time_filter_service.py`
- Test: `tests/monitoring/test_time_filter_service.py`
- Modify: `monitoring/services/crawler_service.py`

- [ ] Write tests proving RFC, ISO and Chinese dates inside 72 hours are accepted.
- [ ] Write tests proving older, future and missing dates are rejected.
- [ ] Run the focused tests and verify they fail because the service is missing.
- [ ] Implement publication-time parsing with Asia/Shanghai as the default timezone.
- [ ] Apply the filter before article fetching and detection.
- [ ] Run the focused tests and crawler tests.

### Task 2: One-to-two sentence extraction

**Files:**
- Create: `monitoring/services/claim_excerpt_service.py`
- Test: `tests/monitoring/test_claim_excerpt_service.py`
- Modify: `monitoring/services/crawler_service.py`

- [ ] Write tests showing weather and suspicious-claim sentences are selected over unrelated article text.
- [ ] Write tests enforcing at most two sentences and 150 Chinese characters.
- [ ] Run the focused tests and verify failure.
- [ ] Implement deterministic sentence scoring and extraction.
- [ ] Use only the excerpt for Doubao, model detection, database content and summary.
- [ ] Run the focused tests and crawler tests.

### Task 3: Public Weibo collector

**Files:**
- Create: `monitoring/collectors/weibo_public.py`
- Create: `tests/fixtures/monitoring/weibo_public.json`
- Test: `tests/monitoring/test_weibo_public_collector.py`
- Modify: `monitoring/collectors/registry.py`
- Modify: `monitoring/config/defaults.py`

- [ ] Write parser tests for public Weibo cards, author, text, URL and created time.
- [ ] Write tests proving non-post cards and missing-time posts are skipped.
- [ ] Run tests and verify failure because the collector is missing.
- [ ] Implement low-frequency keyword collection with deduplication and bounded retries.
- [ ] Detect login, verification and risk-control responses and fail the source without bypass attempts.
- [ ] Register `weibo_public` as an optional default source.
- [ ] Run collector and registry tests.

### Task 4: Verification

**Files:**
- Modify: `monitoring/README.md`

- [ ] Document the 72-hour, short-excerpt and public-Weibo limitations.
- [ ] Run `D:\Miniconda3\envs\security\python.exe -m pytest -p no:cacheprovider tests\monitoring -q`.
- [ ] Run Python compilation checks for every changed module.
- [ ] Perform one bounded live Weibo request; report access restrictions honestly if the public endpoint blocks it.
