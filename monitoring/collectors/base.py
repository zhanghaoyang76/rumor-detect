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
    def parse(self, content: str) -> list[CollectedItem]:
        raise NotImplementedError
