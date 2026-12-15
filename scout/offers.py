"""The offer file contract between the AI agent and this code.

The agent writes one JSON file per safe, fitting ad into the inbox folder. This module checks the file
strictly: an offer reaches the user complete, or not at all (the error names every problem, so the
agent's next run can fix it).
"""
import json
from pathlib import Path

SOURCES = ("olx", "useme", "pracuj", "justjoin", "nofluff", "other")
MEETS = {"yes": "✅", "no": "❌", "partly": "🟡"}
CV_PROFILES = ("helpdesk", "tester", "ai", "it")
REQUIRED = ("url", "source", "title", "company", "pay", "contract", "mode", "salary_proposal")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate(o):
    errs = []
    for f in REQUIRED:
        if not str(o.get(f) or "").strip():
            errs.append(f"missing {f}")
    if o.get("source") not in SOURCES:
        errs.append(f"source must be one of {SOURCES}")
    if not str(o.get("url", "")).startswith("http"):
        errs.append("url must be the ad's link")
    reqs = o.get("requirements") or []
    if not 3 <= len(reqs) <= 5:
        errs.append("requirements: 3-5 items")
    for r in reqs:
        if not str(r.get("text") or "").strip() or r.get("meets") not in MEETS:
            errs.append(f"requirement needs text and meets in yes/no/partly: {r!r}")
    cv = o.get("cv")
    if cv is not None and cv.get("profile") not in CV_PROFILES:
        errs.append(f"cv.profile must be one of {CV_PROFILES}")
    if errs:
        raise ValueError("; ".join(errs))
    return o


def message(o):
    """The Telegram text for one offer: everything needed to decide in about 30 seconds."""
    s = o.get("safety") or {}
    lines = [f"💼 {o['title']}",
             f"🏢 {o['company']} — {s.get('note', '')}",
             f"   🔎 {s.get('url', '')}",
             f"💰 {o['pay']} · {o['contract']}",
             f"📍 {o['mode']}"]
    if o.get("deadline"):
        lines.append(f"🗓 apply by: {o['deadline']}")
    lines.append("Requirements:")
    lines += [f"{MEETS[r['meets']]} {r['text']}" for r in o["requirements"]]
    lines.append(f"💡 Salary to put in the form (suggestion): {o['salary_proposal']}")
    if o.get("why"):
        lines.append(f"👉 {o['why']}")
    lines.append(f"🔗 {o['url']}")
    return "\n".join(lines)
