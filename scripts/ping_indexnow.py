#!/usr/bin/env python3
"""Submit updated bumtrips.com URLs to IndexNow (Bing, DuckDuckGo, etc.)."""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.request

HOST = "bumtrips.com"
KEY = "b7e4c9a2f1d84e6b9c3a5f2d8e1b4c7a"
ENDPOINT = "https://api.indexnow.org/indexnow"


def changed_urls() -> list[str]:
    try:
        out = subprocess.check_output(
            ["git", "diff", "--name-only", "HEAD~1", "HEAD"],
            stderr=subprocess.DEVNULL,
        ).decode()
    except Exception:
        return []

    urls: list[str] = []
    for line in out.splitlines():
        path = line.strip()
        if path == "index.html":
            urls.append(f"https://{HOST}/")
        elif path == "episodes/index.html":
            urls.append(f"https://{HOST}/episodes/")
        elif path.startswith("episodes/") and path.endswith("/index.html"):
            slug_dir = path[:-len("index.html")]
            urls.append(f"https://{HOST}/{slug_dir}")
    return list(dict.fromkeys(urls))


def submit(urls: list[str]) -> None:
    if not urls:
        print("indexnow: no changed HTML URLs to submit")
        return
    payload = {
        "host": HOST,
        "key": KEY,
        "keyLocation": f"https://{HOST}/{KEY}.txt",
        "urlList": urls[:10000],
    }
    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"indexnow: submitted {len(urls)} URL(s) -> HTTP {resp.status}")
    except Exception as e:
        print(f"indexnow: submission skipped/failed ({e})")


def main() -> int:
    args = sys.argv[1:]
    if args == ["--changed"]:
        submit(changed_urls())
    elif args:
        submit(args)
    else:
        submit([f"https://{HOST}/", f"https://{HOST}/episodes/"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
