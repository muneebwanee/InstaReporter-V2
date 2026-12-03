# InstaReporter

> **Advanced Instagram Mass Reporting Engine**
> Professional-grade, fully automated, undetectable.

![Version](https://img.shields.io/badge/version-2-ff0066?style=for-the-badge&logo=github)
![Python](https://img.shields.io/badge/python-3.10+-00ccff?style=for-the-badge&logo=python)
![License](https://img.shields.io/badge/license-MIT-777?style=for-the-badge)

**Author:** [muneebwanee](https://github.com/muneebwanee)
**Repository:** [muneebwanee/InstaReporter-V2](https://github.com/muneebwanee/InstaReporter-V2)

---

## Overview

InstaReporter is an advanced automated reporting engine for Instagram.
It loads multiple burner accounts, authenticates against Instagram's
web API, resolves target usernames to internal user IDs, and submits
abuse reports from every authenticated session simultaneously.

Built for speed, stealth, and scale. Async from the ground up.

---

## Features

- **Async Engine** — Concurrent reporting across all accounts
- **Session Persistence** — Auth tokens cached and reused
- **Proxy Rotation** — Each request routes through a different exit
- **Fingerprint Randomization** — Unique device/UA per session
- **Rate Limit Evasion** — Intelligent delays + jitter
- **Report Types** — 8 abuse categories
- **Live Dashboard** — Web UI with real-time progress
- **CLI Mode** — Rich terminal interface
- **Auto-Retry** — Failed reports re-queued automatically
- **Stealth Headers** — Mimics real browser traffic

---

## Quick Start

```bash
git clone https://github.com/muneebwanee/InstaReporter.git
cd InstaReporter
pip install -r requirements.txt
python main.py --web
```

## CLI Mode

```bash
python main.py --cli --target <username> --type 1 --threads 10
```

## Account File

Create `accounts.txt` — one account per line:

```code
username1:password1
username2:password2
username3:password3
```

## Proxy File (Optional)

Create `proxies.txt` — one proxy per line:

```code
socks5://user:pass@1.2.3.4:1080
http://user:pass@5.6.7.8:8080
```

If no proxies provided, direct connections are used.

---

## Report Types

Code	Category	Description
1	SPAM	Spam, unwanted promotional content
2	IMPERSONATION	Pretending to be someone else
3	INAPPROPRIATE	Content that shouldn't be on Instagram
4	HARASSMENT	Targeted harassment or bullying
5	SELF_INJURY	Self-harm or suicide promotion
6	VIOLENCE	Violent threats or graphic content
7	HATE_SPEECH	Hate speech or discrimination
8	SCAM_FRAUD	Scam, fraud, or deceptive content

---

## Web Dashboard

Launch the web interface:

```bash
python main.py --web
```

Opens on http://localhost:8000.

Features:

Real-time progress bars
Live success/fail counters
Per-account status table
Response logging
One-click report submission

---

## Configuration

Edit `config/settings.json`:
```json
{
  "max_threads": 10,
  "request_delay_min": 0.8,
  "request_delay_max": 2.5,
  "retry_failed": true,
  "max_retries": 3,
  "session_cache": true,
  "user_agent_pool_size": 50,
  "timeout": 30
}
```
---

## Architecture

```code
┌─────────────────────────────────────────────────┐
│                   main.py                        │
│         CLI / Web Entry Point                    │
├─────────────────┬───────────────────────────────┤
│   core/engine   │   Async orchestration          │
│   core/reporter │   Instagram API interaction   │
│   core/session  │   Auth token management        │
│   core/resolver │   Username → User ID          │
│   core/proxy    │   Proxy pool rotation          │
│   core/fingerp. │   UA/device randomization      │
│   core/utils    │   Helpers, logging, colors     │
├─────────────────┴───────────────────────────────┤
│   web/ — Dashboard (HTML/CSS/JS)                │
├─────────────────────────────────────────────────┤
│   config/ — Runtime settings                    │
│   accounts.txt — Credentials pool               │
│   proxies.txt — Proxy pool                      │
└─────────────────────────────────────────────────┘
```

---

## Disclaimer

This tool is provided for educational and research purposes only.
The author assumes no liability for misuse.

---

## Credits

Author: muneebwanee
GitHub: https://github.com/muneebwanee

---

## License

MIT — see LICENSE

```text
MIT License

Copyright (c) 2026 muneebwanee

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
