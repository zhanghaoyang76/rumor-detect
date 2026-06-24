import asyncio
from collections.abc import Awaitable, Callable

from apscheduler.schedulers.asyncio import AsyncIOScheduler


class MonitoringScheduler:
    def __init__(self, *, job: Callable[[], Awaitable]):
        self.job = job
        self._lock = asyncio.Lock()
        self._scheduler = AsyncIOScheduler()

    def start(self, interval_minutes: int, enabled: bool) -> None:
        if not self._scheduler.running:
            self._scheduler.start()
        self.reschedule(interval_minutes, enabled)

    def reschedule(self, interval_minutes: int, enabled: bool) -> None:
        existing = self._scheduler.get_job("network-monitoring")
        if existing:
            self._scheduler.remove_job("network-monitoring")
        if enabled:
            self._scheduler.add_job(
                self.run_now,
                "interval",
                minutes=interval_minutes,
                id="network-monitoring",
                max_instances=1,
                coalesce=True,
                replace_existing=True,
            )

    async def run_now(self) -> dict:
        if self._lock.locked():
            return {"started": False, "message": "采集任务正在运行"}
        async with self._lock:
            result = await self.job()
            return {"started": True, "message": "采集完成", "result": result}

    def shutdown(self) -> None:
        if self._scheduler.running:
            self._scheduler.shutdown(wait=False)

    def is_running(self) -> bool:
        return self._lock.locked()
