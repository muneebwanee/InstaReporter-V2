"""
InstaReporter-V2 — Instagram Report Submission
Author: muneebwanee

Handles the actual report submission against Instagram's web API.
Mimics browser behavior with stealth headers and proper form data.
"""

import asyncio
import random
import time
import json
from typing import Optional
from urllib.parse import urlencode

import aiohttp

from core.fingerprint import FingerprintGenerator
from core.utils import Logger


class InstagramReporter:
    """Submits abuse reports via Instagram's web reporting endpoint."""

    # Instagram web API endpoints
    REPORT_ENDPOINT = "https://www.instagram.com/api/v1/web/reports/report_media/"
    USER_INFO_ENDPOINT = "https://www.instagram.com/api/v1/users/web_profile_info/"
    LOGIN_ENDPOINT = "https://www.instagram.com/api/v1/web/accounts/login/ajax/"
    LOGOUT_ENDPOINT = "https://www.instagram.com/api/v1/web/accounts/logout/"

    # Report type mapping (Instagram's internal codes)
    REPORT_CODES = {
        "spam": 1,
        "impersonation": 2,
        "inappropriate": 3,
        "harassment": 4,
        "self_injury": 5,
        "violence": 6,
        "hate_speech": 7,
        "scam_fraud": 8,
    }

    def __init__(self, config: dict):
        self.config = config
        self.logger = Logger("reporter")
        self.fingerprint_gen = FingerprintGenerator()
        self.timeout = config.get("timeout", 30)

    def _build_headers(
        self,
        session_data: dict,
        fingerprint: dict,
    ) -> dict:
        """Build request headers that mimic a real browser session."""
        headers = {
            "User-Agent": fingerprint.get("user_agent", ""),
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Content-Type": "application/x-www-form-urlencoded",
            "Origin": "https://www.instagram.com",
            "Referer": "https://www.instagram.com/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "X-CSRFToken": session_data.get("csrf_token", ""),
            "X-IG-App-ID": "936619743392459",
            "X-IG-WWW-Claim": session_data.get("www_claim", ""),
            "X-Requested-With": "XMLHttpRequest",
            "X-ASBD-ID": "129477",
        }

        # Add cookie header
        cookies = session_data.get("cookies", {})
        if cookies:
            cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
            headers["Cookie"] = cookie_str

        return headers

    def _build_report_data(
        self,
        target_user_id: str,
        target_username: str,
        report_type: str,
    ) -> str:
        """Build the form data for the report submission."""
        report_code = self.REPORT_CODES.get(report_type, 1)

        data = {
            "reason_id": str(report_code),
            "object_type": "user",
            "object_id": target_user_id,
            "username": target_username,
            "frx_context": json.dumps({
                "report_type": report_code,
                "object_type": "user",
            }),
        }

        return urlencode(data)

    async def submit_report(
        self,
        target_user_id: str,
        target_username: str,
        report_type: str,
        session_data: dict,
        proxy: Optional[str] = None,
    ) -> bool:
        """
        Submit a single abuse report against the target.

        Returns True if the report was accepted, False otherwise.
        """
        fingerprint = self.fingerprint_gen.generate()
        headers = self._build_headers(session_data, fingerprint)
        body = self._build_report_data(target_user_id, target_username, report_type)

        proxy_url = None
        if proxy:
            proxy_url = proxy

        try:
            connector = aiohttp.TCPConnector(
                ssl=False,
                limit=1,
                force_close=True,
            )

            timeout = aiohttp.ClientTimeout(total=self.timeout)

            async with aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
            ) as session:
                async with session.post(
                    self.REPORT_ENDPOINT,
                    headers=headers,
                    data=body,
                    proxy=proxy_url,
                ) as response:
                    status = response.status
                    text = await response.text()

                    if status == 200:
                        try:
                            data = json.loads(text)
                            if data.get("success") or data.get("status") == "ok":
                                self.logger.debug(
                                    f"Report submitted for @{target_username} "
                                    f"(type: {report_type})"
                                )
                                return True
                            else:
                                self.logger.debug(
                                    f"Report response: {text[:200]}"
                                )
                                return False
                        except json.JSONDecodeError:
                            # Some responses are not JSON but still indicate success
                            if status == 200:
                                return True
                            return False
                    else:
                        self.logger.debug(
                            f"Report failed — HTTP {status}: {text[:200]}"
                        )
                        return False

        except asyncio.TimeoutError:
            self.logger.debug(f"Report timeout for @{target_username}")
            return False
        except aiohttp.ClientError as e:
            self.logger.debug(f"Report client error: {e}")
            return False
        except Exception as e:
            self.logger.debug(f"Report exception: {e}")
            return False

    async def check_status(self, session_data: dict) -> dict:
        """Check if a session is still valid by fetching user profile."""
        fingerprint = self.fingerprint_gen.generate()
        headers = self._build_headers(session_data, fingerprint)

        try:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            connector = aiohttp.TCPConnector(ssl=False, force_close=True)

            async with aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
            ) as session:
                async with session.get(
                    "https://www.instagram.com/accounts/edit/",
                    headers={
                        **headers,
                        "Content-Type": None,
                    },
                ) as response:
                    return {
                        "valid": response.status == 200,
                        "status_code": response.status,
                    }
        except Exception:
            return {"valid": False, "status_code": 0}
