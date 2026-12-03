"""
InstaReporter-V2 — Async Report Engine
Author: muneebwanee

Orchestrates authentication, target resolution, and report submission
across multiple concurrent sessions.
"""

import asyncio
import random
import time
from typing import Callable, Optional
from dataclasses import dataclass, field

from core.reporter import InstagramReporter
from core.session import SessionManager
from core.resolver import TargetResolver
from core.proxy import ProxyPool
from core.fingerprint import FingerprintGenerator
from core.utils import Logger


@dataclass
class AccountResult:
    """Result of a single account's operation."""
    username: str
    authenticated: bool = False
    auth_error: Optional[str] = None
    target_resolved: bool = False
    target_id: Optional[str] = None
    report_submitted: bool = False
    report_error: Optional[str] = None
    proxy_used: Optional[str] = None
    duration_ms: float = 0.0


class ReportEngine:
    """
    Async engine that:
    1. Authenticates all accounts concurrently
    2. Resolves the target username to an Instagram user ID
    3. Submits reports from every authenticated session
    4. Tracks all results and provides callbacks for progress
    """

    def __init__(
        self,
        accounts: list[dict],
        proxies: Optional[list[str]],
        config: dict,
        max_threads: int = 10,
    ):
        self.accounts = accounts
        self.config = config
        self.max_threads = max_threads

        self.proxy_pool = ProxyPool(proxies) if proxies else None
        self.fingerprint_gen = FingerprintGenerator()
        self.session_manager = SessionManager(config)
        self.resolver = TargetResolver(config)
        self.reporter = InstagramReporter(config)

        self.logger = Logger("engine")

        # Callbacks for progress tracking
        self.on_auth: Optional[Callable[[bool], None]] = None
        self.on_report: Optional[Callable[[bool], None]] = None
        self.on_complete: Optional[Callable[[list[AccountResult]], None]] = None

        self.results: list[AccountResult] = []
        self._running = False
        self._cancelled = False

    def cancel(self):
        """Signal cancellation to all running tasks."""
        self._cancelled = True
        self._running = False

    async def run(self, target: str, report_type: str):
        """
        Execute the full reporting pipeline.
        """
        self._running = True
        start = time.perf_counter()

        self.logger.info(f"Starting operation — target: @{target}, type: {report_type}")

        semaphore = asyncio.Semaphore(self.max_threads)

        # ---- Phase 1: Concurrent authentication + resolution ----
        self.logger.info(f"Authenticating {len(self.accounts)} accounts...")

        auth_tasks = []
        for account in self.accounts:
            task = asyncio.create_task(
                self._process_account(account, target, report_type, semaphore)
            )
            auth_tasks.append(task)

        self.results = await asyncio.gather(*auth_tasks, return_exceptions=True)

        # Filter out exceptions, keep AccountResult objects
        clean_results = []
        for r in self.results:
            if isinstance(r, AccountResult):
                clean_results.append(r)
            elif isinstance(r, Exception):
                self.logger.error(f"Task exception: {r}")
        self.results = clean_results

        # ---- Done ----
        elapsed = time.perf_counter() - start
        self._running = False

        success_count = sum(1 for r in self.results if r.report_submitted)
        self.logger.info(
            f"Operation complete — {success_count}/{len(self.results)} "
            f"reports submitted in {elapsed:.2f}s"
        )

        if self.on_complete:
            self.on_complete(self.results)

    async def _process_account(
        self,
        account: dict,
        target: str,
        report_type: str,
        semaphore: asyncio.Semaphore,
    ) -> AccountResult:
        """Process a single account: auth → resolve → report."""
        if self._cancelled:
            return AccountResult(username=account["username"])

        result = AccountResult(username=account["username"])
        start = time.perf_counter()

        async with semaphore:
            try:
                # Assign proxy if available
                if self.proxy_pool and self.proxy_pool.has_available():
                    proxy = self.proxy_pool.get_next()
                    result.proxy_used = proxy
                else:
                    proxy = None

                # Generate fingerprint for this session
                fingerprint = self.fingerprint_gen.generate()

                # ---- Authenticate ----
                session_data = await self.session_manager.authenticate(
                    username=account["username"],
                    password=account["password"],
                    proxy=proxy,
                    fingerprint=fingerprint,
                )

                if session_data is None:
                    result.authenticated = False
                    result.auth_error = "Authentication failed"
                    if self.on_auth:
                        self.on_auth(False)
                    result.duration_ms = (time.perf_counter() - start) * 1000
                    return result

                result.authenticated = True
                if self.on_auth:
                    self.on_auth(True)

                # ---- Resolve target ----
                target_id = await self.resolver.resolve(
                    target=target,
                    session_data=session_data,
                    proxy=proxy,
                )

                if target_id is None:
                    result.target_resolved = False
                    result.report_submitted = False
                    result.report_error = "Could not resolve target"
                    if self.on_report:
                        self.on_report(False)
                    result.duration_ms = (time.perf_counter() - start) * 1000
                    return result

                result.target_resolved = True
                result.target_id = target_id

                # ---- Random delay for rate-limit evasion ----
                delay_min = self.config.get("request_delay_min", 0.8)
                delay_max = self.config.get("request_delay_max", 2.5)
                delay = random.uniform(delay_min, delay_max)
                await asyncio.sleep(delay)

                # ---- Submit report ----
                report_result = await self.reporter.submit_report(
                    target_user_id=target_id,
                    target_username=target,
                    report_type=report_type,
                    session_data=session_data,
                    proxy=proxy,
                )

                if report_result:
                    result.report_submitted = True
                    if self.on_report:
                        self.on_report(True)
                else:
                    result.report_submitted = False
                    result.report_error = "Report submission failed"
                    if self.on_report:
                        self.on_report(False)

            except Exception as e:
                self.logger.error(f"[{account['username']}] Error: {e}")
                result.report_error = str(e)
                if self.on_report:
                    self.on_report(False)

            result.duration_ms = (time.perf_counter() - start) * 1000
            return result

        return result
