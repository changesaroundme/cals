#!/usr/bin/env python3
"""Print CAM_RELAY_URL=... and CAM_RELAY_KEY=... lines for $GITHUB_ENV.

The relay key is derived from the Cloudflare token (the deploy workflow
derives it the same way), so the only secrets to add by hand are
CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID. The workers.dev address
comes from Cloudflare's API. Prints nothing when either secret is missing
or the lookup fails: the build then fetches directly, as before.
"""
import hashlib
import json
import os
import sys
import urllib.request

WORKER = "cam-relay"


def relay_key(token: str) -> str:
    return hashlib.sha256(f"cam-relay:{token}".encode()).hexdigest()


def main() -> int:
    token = os.environ.get("CF_TOKEN", "").strip()
    account = os.environ.get("CF_ACCOUNT", "").strip()
    if not token or not account:
        print("relay: Cloudflare secrets not set; fetching directly", file=sys.stderr)
        return 0
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{account}/workers/subdomain",
        headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            sub = json.load(r)["result"]["subdomain"]
    except Exception as exc:  # never block the build on this
        print(f"relay: could not look up the workers.dev subdomain ({exc}); fetching directly",
              file=sys.stderr)
        return 0
    key = relay_key(token)
    print(f"::add-mask::{key}", file=sys.stderr)
    print(f"CAM_RELAY_URL=https://{WORKER}.{sub}.workers.dev")
    print(f"CAM_RELAY_KEY={key}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
