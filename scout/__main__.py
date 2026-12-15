"""Command line.

  python -m scout run [--inbox samples/inbox] [--work work] [--base-cv samples/base-cv.json]
      imports every offer JSON the agent wrote: validate -> safety -> dedup -> tailored CV -> Telegram (or dry-run)
  python -m scout decide <action>:<key> --offer <file> [--note "..."]
      simulates a button press (apply / reject / fix / later)
"""
import argparse
import json
import re
import sys
from pathlib import Path

from scout import cv as cvmod
from scout import offers, safety
from scout.decisions import Decisions
from scout.dedup import Ledger, ad_key
from scout.notify import Notifier, load_env


def slug(text, maxlen=40):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:maxlen] or "offer"


def run(inbox, work, base_cv, env_path=".env", out=print):
    work = Path(work)
    ledger = Ledger(work / "seen.md")
    env = load_env(env_path)
    notifier = Notifier(env.get("TELEGRAM_BOT_TOKEN", ""), env.get("TELEGRAM_CHAT_ID", ""), out=out)
    base = cvmod.load_base(base_cv) if base_cv else None
    result = {"sent": [], "skipped_seen": [], "unsafe": [], "invalid": []}
    for path in sorted(Path(inbox).glob("*.json")):
        try:
            o = offers.validate(offers.load(path))
        except (ValueError, json.JSONDecodeError) as ex:
            result["invalid"].append({"file": path.name, "error": str(ex)})
            continue
        key = ad_key(o["url"])
        if ledger.seen(o["url"]):
            result["skipped_seen"].append(key)
            continue
        ok, reasons = safety.is_safe(o, o.get("ad_text", ""))
        if not ok:
            ledger.append(o["url"], "REJECTED: " + ", ".join(reasons))
            result["unsafe"].append({"key": key, "reasons": reasons})
            continue
        text = offers.message(o)
        if base and o.get("cv"):
            cv_dir = work / "cv"
            cv_dir.mkdir(parents=True, exist_ok=True)
            cv_path = cv_dir / f"{slug(o['company'])}-{slug(o['title'], 24)}.html"
            cv_path.write_text(cvmod.to_html(cvmod.tailor(base, o["cv"])), encoding="utf-8")
            text += f"\n📄 tailored CV: {cv_path.as_posix()}"
        notifier.send(text, offer_key=key)
        ledger.append(o["url"], "SHOWN")
        result["sent"].append(key)
    return result


def main(argv=None):
    p = argparse.ArgumentParser(prog="scout")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--inbox", default="samples/inbox")
    r.add_argument("--work", default="work")
    r.add_argument("--base-cv", default="samples/base-cv.json")
    r.add_argument("--env", default=".env")
    d = sub.add_parser("decide")
    d.add_argument("callback")
    d.add_argument("--offer", required=True)
    d.add_argument("--note")
    d.add_argument("--work", default="work")
    a = p.parse_args(argv)
    if a.cmd == "run":
        res = run(a.inbox, a.work, a.base_cv, a.env)
    else:
        dec = Decisions(a.work, Ledger(Path(a.work) / "seen.md"))
        res = {"result": dec.handle(a.callback, offers.load(a.offer), note=a.note)}
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
