"""Dedup: every job ad gets a stable key, and a plain-text ledger remembers every ad already judged.

The same ad often shows up under several URL variants (tracking parameters, a changed title slug,
page 2 of a listing). The key is taken from the ad's own id in the URL, so a seen ad is never sent twice.
"""
import re
from datetime import datetime
from pathlib import Path

# (pattern, prefix): the first group is the ad's id on that site
KEY_PATTERNS = (
    (r"olx\.pl/.*-(ID[0-9A-Za-z]+)\.html", "olx:"),
    (r"useme\.com/[a-z]{2}/jobs/[^/]*,(\d+)", "useme:"),
    (r"pracuj\.pl/praca/[^?#]*,oferta,(\d+)", "pracuj:"),
    (r"justjoin\.it/job-offer/([a-z0-9-]+)", "jj:"),
    (r"nofluffjobs\.com/(?:[a-z]{2}/)?job/([a-z0-9-]+)", "nf:"),
)


def ad_key(url):
    """A stable id for one ad. Unknown sites fall back to the URL without query/fragment, lower-case."""
    u = (url or "").strip()
    for pattern, prefix in KEY_PATTERNS:
        m = re.search(pattern, u, re.I)
        if m:
            return prefix + m.group(1)
    return re.sub(r"[?#].*$", "", u).rstrip("/").lower()


class Ledger:
    """`seen.md`: one line per judged ad: `YYYY-MM-DD HH:MM | VERDICT | url`.

    Plain text on purpose: the AI agent can append to it with a file tool, and a human can read it.
    """

    def __init__(self, path):
        self.path = Path(path)

    def keys(self):
        if not self.path.exists():
            return set()
        text = self.path.read_text(encoding="utf-8")
        return {ad_key(u) for u in re.findall(r"https?://\S+", text)}

    def seen(self, url):
        return ad_key(url) in self.keys()

    def append(self, url, verdict, now=None):
        now = now or datetime.now()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(f"{now:%Y-%m-%d %H:%M} | {verdict} | {url}\n")

    def count_today(self, verdict, today=None):
        if not self.path.exists():
            return 0
        day = (today or datetime.now()).strftime("%Y-%m-%d")
        return sum(1 for line in self.path.read_text(encoding="utf-8").splitlines()
                   if line.startswith(day) and f"| {verdict}" in line)
