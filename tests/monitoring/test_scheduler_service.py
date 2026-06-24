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
