# -*- coding: utf-8 -*-
"""Find the ASlib curated-data download URLs."""
import re
import urllib.request

URLS = [
    "https://www.aslib.net/curated-data/",
    "https://www.aslib.net/curated-data",
    "https://www.aslib.net/",
]

for u in URLS:
    try:
        html = urllib.request.urlopen(u, timeout=45).read().decode("utf-8", "replace")
        print("==", u, len(html))
        links = sorted(set(re.findall(r'href="([^"]+)"', html)))
        for link in links[:60]:
            print("   ", link)
        break
    except Exception as exc:  # noqa: BLE001
        print("!!", u, type(exc).__name__, exc)
