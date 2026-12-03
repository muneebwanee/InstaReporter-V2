"""
InstaReporter-V2 — Session Management
Author: muneebwanee

Handles Instagram authentication, session token extraction,
and cookie management for each reporting account.
"""

import asyncio
import json
import re
from typing import Optional
from pathlib import Path

import aiohttp

from core.fingerprint import FingerprintGenerator
from core.utils import Logger


class SessionManager:
    """Manages authentication and session tokens for Instagram accounts."""

    LOGIN_URL = "https://www.instagram.com/api/v1/web/accounts/login/ajax/"
    HOME_URL = "https://www.instagram.com/"

    def __init__(self, config: dict):
        self.config = config
        self.logger = Logger("session")
        self.fingerprint_gen = FingerprintGenerator()
        self.timeout = config.get("timeout", 30)
        self.session_cache = config.get("session_cache", True)

        self._cached_sessions: dict[str, dict] = {}

    async def authenticate(
        self,
        username: str,
        password: str,
        proxy: Optional[str] = None,
        fingerprint: Optional[dict] = None,
    ) -> Optional[dict]:
        """
        Authenticate an Instagram account and extract session tokens.

        Returns a dict containing:
            - csrf_token: str
            - session_id: str
            - ds_user_id: str
            - cookies: dict
            - www_claim: str
            - user_agent: str

        Returns None if authentication fails.
        """
        # Check cache first
        if self.session_cache and username in self._cached_sessions:
            cached = self._cached_sessions[username]
            # Check if session is still valid (skip check, assume valid for now)
            self.logger.debug(f"[{username}] Using cached session")
            return cached

        if fingerprint is None:
            fingerprint = self.fingerprint_gen.generate()

        user_agent = fingerprint.get("user_agent", "")

        headers = {
            "User-Agent": user_agent,
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Content-Type": "application/x-www-form-urlencoded",
            "Origin": "https://www.instagram.com",
            "Referer": "https://www.instagram.com/accounts/login/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "X-CSRFToken": fingerprint.get("csrf_token", ""),
            "X-IG-App-ID": "936619743392459",
            "X-Requested-With": "XMLHttpRequest",
            "X-ASBD-ID": "129477",
        }

        # First, visit the login page to get fresh cookies and CSRF token
        connector = aiohttp.TCPConnector(ssl=False, force_close=True)
        timeout = aiohttp.ClientTimeout(total=self.timeout)

        try:
            async with aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
            ) as session:

                # ---- Step 1: Get CSRF token from login page ----
                async with session.get(
                    self.HOME_URL,
                    headers={"User-Agent": user_agent},
                    proxy=proxy,
                ) as response:
                    page_text = await response.text()
                    page_cookies = response.cookies

                    # Extract CSRF token from the page
                    csrf_match = re.search(
                        r'"csrf_token":"([^"]+)"',
                        page_text
                    )
                    if csrf_match:
                        csrf_token = csrf_match.group(1)
                    else:
                        csrf_token = ""

                    # Collect cookies
                    cookies = {}
                    for key, morsel in response.cookies.items():
                        cookies[key] = morsel.value

                    # Also extract from Set-Cookie headers
                    if "csrftoken" in cookies:
                        csrf_token = cookies["csrftoken"]

                if not csrf_token:
                    self.logger.debug(f"[{username}] Could not get CSRF token")
                    return None

                # Update headers with real CSRF token
                headers["X-CSRFToken"] = csrf_token
                headers["Cookie"] = "; ".join(
                    f"{k}={v}" for k, v in cookies.items()
                )

                # ---- Step 2: Submit login ----
                login_data = {
                    "username": username,
                    "password": password,
                    "queryParams": "{}",
                    "optIntoOneTap": "false",
                }

                # URL-encode the data
                from urllib.parse import urlencode
                body = urlencode(login_data)

                async with session.post(
                    self.LOGIN_URL,
                    headers=headers,
                    data=body,
                    proxy=proxy,
                ) as response:
                    status = response.status
                    text = await response.text()

                    # Collect all cookies from the response
                    for key, morsel in response.cookies.items():
                        cookies[key] = morsel.value

                    # Parse Set-Cookie headers for additional cookies
                    set_cookies = response.headers.getall("Set-Cookie", [])
                    for sc in set_cookies:
                        parts = sc.split(";")[0].split("=", 1)
                        if len(parts) == 2:
                            cookies[parts[0].strip()] = parts[1].strip()

                    if status != 200:
                        self.logger.debug(
                            f"[{username}] Login HTTP {status}"
                        )
                        return None

                    try:
                        data = json.loads(text)
                    except json.JSONDecodeError:
                        self.logger.debug(f"[{username}] Login response not JSON")
                        return None

                    # Check for authentication success
                    authenticated = data.get("authenticated", False)
                    user_id = data.get("userId", "")

                    if not authenticated:
                        # Check for checkpoint/challenge
                        checkpoint = data.get("checkpoint_url", "")
                        if checkpoint:
                            self.logger.debug(
                                f"[{username}] Checkpoint required: {checkpoint}"
                            )
                        else:
                            self.logger.debug(
                                f"[{username}] Login failed — invalid credentials"
                            )
                        return None

                    # Extract session tokens
                    session_id = cookies.get("sessionid", "")
                    ds_user_id = cookies.get("ds_user_id", str(user_id))
                    www_claim = response.headers.get("x-ig-set-www-claim", "")

                    session_data = {
                        "csrf_token": csrf_token,
                        "session_id": session_id,
                        "ds_user_id": ds_user_id,
                        "cookies": cookies,
                        "www_claim": www_claim,
                        "user_agent": user_agent,
                        "user_id": str(user_id),
                    }

                    # Cache the session
                    if self.session_cache:
                        self._cached_sessions[username] = session_data

                    self.logger.debug(f"[{username}] Authenticated successfully")
                    return session_data

        except asyncio.TimeoutError:
            self.logger.debug(f"[{username}] Authentication timeout")
            return None
        except aiohttp.ClientError as e:
            self.logger.debug(f"[{username}] Client error: {e}")
            return None
        except Exception as e:
            self.logger.debug(f"[{username}] Auth exception: {e}")
            return None

    def clear_cache(self, username: Optional[str] = None):
        """Clear cached sessions (all or specific)."""
        if username:
            self._cached_sessions.pop(username, None)
        else:
            self._cached_sessions.clear()

    def get_cached_count(self) -> int:
        """Return number of cached sessions."""
        return len(self._cached_sessions)
