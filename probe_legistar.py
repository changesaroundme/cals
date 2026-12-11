"""Temporary diagnostic. Asks Legistar the same things the build asks, with
the build's own User-Agent, and prints what comes back."""
import re
import requests
from build import USER_AGENT

NEW_UA = USER_AGENT.replace("changesaroundme/calendars", "changesaroundme/cals")
URLS = [
    "https://austintexas.legistar.com/Calendar.aspx",
    "https://capmetrotx.legistar.com/Calendar.aspx",
    "https://webapi.legistar.com/v1/austintexas/events?$top=2&$orderby=EventDate desc",
    "https://webapi.legistar.com/v1/capmetrotx/events?$top=2&$orderby=EventDate desc",
    "https://austintexas.legistar.com/robots.txt",
]
print("runner ip:", requests.get("https://api.ipify.org", timeout=20).text)
for label, ua in (("build UA", USER_AGENT), ("build UA, new repo name", NEW_UA)):
    print(f"\n===== {label}: {ua}")
    for url in URLS:
        try:
            r = requests.get(url, headers={"User-Agent": ua}, timeout=30)
        except Exception as exc:  # noqa: BLE001
            print(f"{url}\n  EXCEPTION {type(exc).__name__}: {exc}")
            continue
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.text))[:400]
        keep = {k: v for k, v in r.headers.items() if k.lower() in (
            "server", "via", "x-cache", "cf-ray", "x-azure-ref", "x-cdn",
            "content-type", "content-length", "retry-after", "x-powered-by",
            "x-amz-cf-id", "x-akamai-request-id", "set-cookie")}
        if "Set-Cookie" in keep:
            keep["Set-Cookie"] = keep["Set-Cookie"][:60] + "..."
        print(f"{url}\n  {r.status_code} {len(r.content)} bytes\n  {keep}\n  body: {text}")
