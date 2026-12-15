"""Telegram delivery: one message per offer, with four buttons.

Without TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID in .env the module runs in dry-run mode and prints the
request it would send, so the project runs end to end on any machine with no account at all.
"""
import json
import urllib.request
from pathlib import Path

API = "https://api.telegram.org/bot{token}/{method}"

BUTTONS = (("✅ Apply", "apply"), ("❌ Reject", "reject"), ("✏️ Fix", "fix"), ("⏰ Later", "later"))


def load_env(path=".env"):
    p = Path(path)
    env = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def keyboard(offer_key):
    """Inline keyboard; callback data is `<action>:<offer key>` (Telegram allows up to 64 bytes)."""
    row = [{"text": text, "callback_data": f"{action}:{offer_key}"[:64]} for text, action in BUTTONS]
    return {"inline_keyboard": [row[:2], row[2:]]}


class Notifier:
    def __init__(self, token="", chat_id="", out=print):
        self.token, self.chat_id, self.out = token, chat_id, out

    @property
    def dry_run(self):
        return not (self.token and self.chat_id)

    def send(self, text, offer_key=None):
        payload = {"chat_id": self.chat_id or "<dry-run>", "text": text}
        if offer_key:
            payload["reply_markup"] = keyboard(offer_key)
        if self.dry_run:
            self.out("[dry-run] sendMessage " + json.dumps(payload, ensure_ascii=False, indent=2))
            return {"ok": True, "dry_run": True}
        req = urllib.request.Request(API.format(token=self.token, method="sendMessage"),
                                     data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
