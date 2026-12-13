"""Send requests for hosts that block GitHub's runners through a relay.

Since 7 Dec 2026 Legistar's content network (Akamai) answers every request
from GitHub-hosted runners with 403 -- calendar pages, the web API, even
robots.txt -- while the same requests from elsewhere work. The relay is a
small Cloudflare Worker (relay/worker.js) that forwards a GET or POST for
an allowlisted host and returns the answer unchanged.

Configured by environment only, so local runs and forks behave as before:
  CAM_RELAY_URL   https://cam-relay.<account>.workers.dev
  CAM_RELAY_KEY   shared secret the worker checks (header X-Relay-Key)
Unset either one and nothing is relayed.
"""
from __future__ import annotations

import os
from urllib.parse import urlsplit

import requests

# Hosts known to refuse GitHub's runners. Keep in step with ALLOWED_HOST in
# relay/worker.js (the worker refuses anything else).
RELAYED_SUFFIXES = (".legistar.com",)


def relayed(url: str, relay: str) -> str | None:
    """https://x.legistar.com/a?b=1 -> <relay>/x.legistar.com/a?b=1, or None."""
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not host.endswith(RELAYED_SUFFIXES):
        return None
    tail = parts.path or "/"
    if parts.query:
        tail += "?" + parts.query
    return f"{relay.rstrip('/')}/{host}{tail}"


class RelaySession(requests.Session):
    def __init__(self, relay: str | None = None, key: str | None = None):
        super().__init__()
        self.relay = relay if relay is not None else os.environ.get("CAM_RELAY_URL", "")
        self.relay_key = key if key is not None else os.environ.get("CAM_RELAY_KEY", "")

    def request(self, method, url, *args, **kwargs):
        target = relayed(str(url), self.relay) if (self.relay and self.relay_key) else None
        if target:
            headers = dict(kwargs.pop("headers", None) or {})
            headers["X-Relay-Key"] = self.relay_key
            resp = super().request(method, target, *args, headers=headers, **kwargs)
            resp.url = str(url)  # callers parse links relative to the real page
            return resp
        return super().request(method, url, *args, **kwargs)


def _selftest() -> None:
    r = "https://relay.example.workers.dev/"
    assert relayed("https://capmetrotx.legistar.com/Calendar.aspx", r) == \
        "https://relay.example.workers.dev/capmetrotx.legistar.com/Calendar.aspx"
    assert relayed("https://webapi.legistar.com/v1/austintexas/events?$top=2", r) == \
        "https://relay.example.workers.dev/webapi.legistar.com/v1/austintexas/events?$top=2"
    assert relayed("https://www.austintexas.gov/x", r) is None
    assert relayed("http://capmetrotx.legistar.com/", r) is None
    assert relayed("https://legistar.com.evil.example/", r) is None
