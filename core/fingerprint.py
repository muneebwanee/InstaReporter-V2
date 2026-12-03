"""
InstaReporter-V2 — Browser Fingerprint Generator
Author: muneebwanee

Generates randomized, realistic browser fingerprints for each
session to avoid detection and pattern matching.
"""

import random
import string
import hashlib
import time


class FingerprintGenerator:
    """Generates unique, realistic browser fingerprints."""

    # Real Chrome user agents by platform
    CHROME_UAS = [
        # Windows 10/11 Chrome
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
        # macOS Chrome
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        # Linux Chrome
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    ]

    # Firefox UAs
    FIREFOX_UAS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14.2; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
    ]

    # Safari UAs
    SAFARI_UAS = [
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    ]

    def __init__(self, pool_size: int = 50):
        self.pool_size = pool_size
        self._pool: list[dict] = []
        self._build_pool()

    def _build_pool(self):
        """Pre-generate a pool of unique fingerprints."""
        all_uas = self.CHROME_UAS + self.FIREFOX_UAS + self.SAFARI_UAS

        for _ in range(self.pool_size):
            ua = random.choice(all_uas)
            browser = self._detect_browser(ua)
            platform = self._detect_platform(ua)

            fingerprint = {
                "user_agent": ua,
                "browser": browser,
                "platform": platform,
                "screen_width": random.choice([1920, 2560, 1440, 1366, 3840]),
                "screen_height": random.choice([1080, 1440, 900, 768, 2160]),
                "timezone": random.choice([
                    "America/New_York", "America/Chicago", "America/Denver",
                    "America/Los_Angeles", "Europe/London", "Europe/Paris",
                    "Europe/Berlin", "Asia/Tokyo", "Asia/Singapore",
                ]),
                "language": random.choice(["en-US", "en-GB", "en"]),
                "device_memory": random.choice([2, 4, 8, 16, 32]),
                "hardware_concurrency": random.choice([2, 4, 8, 12, 16]),
                "csrf_token": self._generate_csrf(),
                "client_id": self._generate_client_id(),
                "fingerprint_hash": "",
            }

            fingerprint["fingerprint_hash"] = hashlib.md5(
                json.dumps(fingerprint, sort_keys=True).encode()
            ).hexdigest()

            self._pool.append(fingerprint)

    def generate(self) -> dict:
        """Return a random fingerprint from the pool."""
        return random.choice(self._pool)

    def _detect_browser(self, ua: str) -> str:
        if "Chrome" in ua and "Edg" not in ua:
            return "chrome"
        elif "Firefox" in ua:
            return "firefox"
        elif "Safari" in ua and "Chrome" not in ua:
            return "safari"
        return "chrome"

    def _detect_platform(self, ua: str) -> str:
        if "Windows" in ua:
            return "windows"
        elif "Macintosh" in ua or "Mac OS" in ua:
            return "macos"
        elif "Linux" in ua:
            return "linux"
        return "windows"

    def _generate_csrf(self) -> str:
        """Generate a realistic CSRF token."""
        return "".join(random.choices(string.ascii_lowercase + string.digits, k=32))

    def _generate_client_id(self) -> str:
        """Generate a realistic Instagram client ID."""
        return f"android-{random.randint(1000000000000, 9999999999999)}"
