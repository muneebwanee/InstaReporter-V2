"""
InstaReporter-V2 — Proxy Pool Manager
Author: muneebwanee

Rotates through a pool of proxies, distributing requests
across different exit points.
"""

import itertools
import threading
from typing import Optional


class ProxyPool:
    """Round-robin proxy rotation with health tracking."""

    def __init__(self, proxies: list[str]):
        self._proxies = proxies
        self._cycle = itertools.cycle(proxies) if proxies else None
        self._lock = threading.Lock()
        self._failed: set[str] = set()
        self._in_use: set[str] = set()

    def has_available(self) -> bool:
        """Check if any proxies are available."""
        if not self._proxies:
            return False
        available = [p for p in self._proxies if p not in self._failed]
        return len(available) > 0

    def get_next(self) -> Optional[str]:
        """Get the next proxy in rotation."""
        if not self._cycle:
            return None

        with self._lock:
            # Try to find a non-failed proxy
            for _ in range(len(self._proxies)):
                proxy = next(self._cycle)
                if proxy not in self._failed:
                    self._in_use.add(proxy)
                    return proxy

            # All failed — reset and try again
            self._failed.clear()
            proxy = next(self._cycle)
            return proxy

    def mark_failed(self, proxy: str):
        """Mark a proxy as failed/unhealthy."""
        with self._lock:
            self._failed.add(proxy)
            self._in_use.discard(proxy)

    def mark_success(self, proxy: str):
        """Mark a proxy as successfully used."""
        with self._lock:
            self._in_use.discard(proxy)

    def get_stats(self) -> dict:
        """Return pool statistics."""
        return {
            "total": len(self._proxies),
            "failed": len(self._failed),
            "in_use": len(self._in_use),
            "available": len(self._proxies) - len(self._failed) - len(self._in_use),
        }
