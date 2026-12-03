"""
InstaReporter-V2 — Target Username Resolver
Author: muneebwanee

Resolves Instagram usernames to internal user IDs required
for report submission.
"""

import asyncio
import json
from typing import Optional

import aiohttp

from core.fingerprint import FingerprintGenerator
from core.utils import Logger


class TargetResolver:
    """Resolves Instagram usernames to user IDs."""

    def __init__(self, config: dict):
        self.config = config
        self.logger = Logger("resolver")
        self.fingerprint_gen = FingerprintGenerator()
        self.timeout = config.get("timeout", 30)

        # Cache resolved targets
        self._cache: dict[str, str] = {}

    async def resolve(
        self,
        target: str,
        session_data: dict,
        proxy: Optional[str] = None,
    ) -> Optional[str]:
        """
        Resolve a username to Instagram's internal user ID.

        Returns the user ID string, or None if resolution fails.
        """
        # Check cache
        if target in self._cache:
            return self._cache[target]

        fingerprint = self.fingerprint_gen.generate()
        user_agent = fingerprint.get("user_agent", "")

        headers = {
            "User-Agent": user_agent,
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Referer": f"https://www.instagram.com/{target}/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "X-CSRFToken": session_data.get("csrf_token", ""),
            "X-IG-App-ID": "936619743392459",
            "X-IG-WWW-Claim": session_data.get("www_claim", ""),
            "X-Requested-With": "XMLHttpRequest",
            "X-ASBD-ID": "129477",
        }

        # Build cookie header
        cookies = session_data.get("cookies", {})
        if cookies:
            cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
            headers["Cookie"] = cookie_str

        url = f"https://www.instagram.com/api/v1/users/web_profile_info/?username={target}"

        try:
            connector = aiohttp.TCPConnector(ssl=False, force_close=True)
            timeout = aiohttp.ClientTimeout(total=self.timeout)

            async with aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
            ) as session:
                async with session.get(
                    url,
                    headers=headers,
                    proxy=proxy,
                ) as response:
                    if response.status != 200:
                        self.logger.debug(
                            f"Resolve failed — HTTP {response.status} for @{target}"
                        )
                        return None

                    text = await response.text()
                    data = json.loads(text)

                    user_data = data.get("data", {}).get("user", {})
                    user_id = user_data.get("id", "")

                    if not user_id:
                        self.logger.debug(f"No user ID found for @{target}")
                        return None

                    # Cache it
                    self._cache[target] = str(user_id)
                    self.logger.debug(f"Resolved @{target} → {user_id}")
                    return str(user_id)

        except asyncio.TimeoutError:
            self.logger.debug(f"Resolve timeout for @{target}")
            return None
        except json.JSONDecodeError:
            self.logger.debug(f"Resolve JSON error for @{target}")
            return None
        except Exception as e:
            self.logger.debug(f"Resolve exception: {e}")
            return None
