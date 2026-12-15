"""What a button press does. Note what is NOT here: nothing applies to a job or contacts anyone.

✅ Apply  -> the offer is queued in `to-apply.md`. It is submitted later in a supervised session, not by this pipeline.
❌ Reject -> a REJECTED line in the ledger; the ad never comes back.
✏️ Fix    -> the user's next message becomes a correction note for the agent's next run.
⏰ Later  -> the offer is shown again on the next run, at most twice; the third time it is dropped.
"""
import json
from datetime import datetime
from pathlib import Path

MAX_LATER = 2


class Decisions:
    def __init__(self, folder, ledger):
        self.folder = Path(folder)
        self.ledger = ledger
        self.state_path = self.folder / "state.json"

    def _state(self):
        if self.state_path.exists():
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        return {"later": {}, "fixes": []}

    def _save(self, st):
        self.folder.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")

    def handle(self, callback_data, offer, note=None, now=None):
        action, _, key = callback_data.partition(":")
        now = now or datetime.now()
        st = self._state()
        if action == "apply":
            q = self.folder / "to-apply.md"
            self.folder.mkdir(parents=True, exist_ok=True)
            with q.open("a", encoding="utf-8") as f:
                f.write(f"| {now:%Y-%m-%d %H:%M} | approved | {offer['title']} | {offer['company']} | {offer['url']} |\n")
            self.ledger.append(offer["url"], "APPROVED", now)
            return "queued: submitted later in a supervised session, not by this pipeline"
        if action == "reject":
            self.ledger.append(offer["url"], "REJECTED", now)
            return "rejected: it will not come back"
        if action == "fix":
            st["fixes"].append({"key": key, "note": note or "", "offer": offer})
            self._save(st)
            return "noted: the next run applies the correction"
        if action == "later":
            n = st["later"].get(key, 0) + 1
            if n > MAX_LATER:
                self.ledger.append(offer["url"], "DROPPED (later x3)", now)
                st["later"].pop(key, None)
                self._save(st)
                return "dropped after 3x later"
            st["later"][key] = n
            self._save(st)
            return f"later ({n}/{MAX_LATER})"
        raise ValueError(f"unknown action {action!r}")
