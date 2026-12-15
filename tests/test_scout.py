import json
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from scout import cv as cvmod
from scout import offers, safety
from scout.__main__ import run
from scout.decisions import Decisions
from scout.dedup import Ledger, ad_key
from scout.notify import Notifier, keyboard

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"


class DedupTest(unittest.TestCase):
    def test_same_ad_under_url_variants_has_one_key(self):
        a = "https://www.pracuj.pl/praca/junior-it,oferta,9000000001?s=abc&utm_source=x"
        b = "https://www.pracuj.pl/praca/junior-it-support-zmieniony-tytul,oferta,9000000001"
        self.assertEqual(ad_key(a), ad_key(b))
        self.assertEqual(ad_key(a), "pracuj:9000000001")

    def test_known_sites(self):
        self.assertEqual(ad_key("https://www.olx.pl/oferta/praca/x-CID4-IDabc12.html"), "olx:IDabc12")
        self.assertEqual(ad_key("https://useme.com/pl/jobs/prosty-crm,123456/"), "useme:123456")
        self.assertEqual(ad_key("https://justjoin.it/job-offer/firma-junior-qa"), "jj:firma-junior-qa")
        self.assertEqual(ad_key("https://nofluffjobs.com/pl/job/support-firma"), "nf:support-firma")
        self.assertEqual(ad_key("https://Example.com/Jobs/1/?a=b#c"), "https://example.com/jobs/1")

    def test_ledger(self):
        with tempfile.TemporaryDirectory() as d:
            led = Ledger(Path(d) / "seen.md")
            self.assertFalse(led.seen("https://useme.com/pl/jobs/a,1/"))
            led.append("https://useme.com/pl/jobs/a,1/", "SHOWN", datetime(2026, 12, 15, 8, 0))
            self.assertTrue(led.seen("https://useme.com/pl/jobs/other-title,1/"))
            self.assertEqual(led.count_today("SHOWN", datetime(2026, 12, 15)), 1)


class SafetyTest(unittest.TestCase):
    def test_red_flags(self):
        self.assertIn("contact moved to a messenger", safety.red_flags("Pisz na WhatsApp"))
        self.assertIn("asks the candidate for money", safety.red_flags("Wymagany pakiet startowy 199 zl"))
        self.assertIn("commission only", safety.red_flags("Wynagrodzenie: % od zleceń"))
        self.assertEqual(safety.red_flags("Helpdesk, Windows 11, umowa o pracę, Kraków"), [])

    def test_agent_ok_is_not_enough(self):
        o = offers.load(SAMPLES / "inbox" / "2026-12-15-0800-3.json")
        ok, reasons = safety.is_safe(o, o["ad_text"])
        self.assertFalse(ok)
        self.assertGreaterEqual(len(reasons), 2)

    def test_needs_proof_of_employer(self):
        ok, reasons = safety.is_safe({"company": "X", "safety": {"verdict": "OK"}})
        self.assertFalse(ok)
        self.assertIn("no proof of the employer (register link + note)", reasons)


class OfferTest(unittest.TestCase):
    def test_samples_are_valid_and_marked_fake(self):
        for p in sorted((SAMPLES / "inbox").glob("*.json")):
            o = offers.validate(offers.load(p))
            self.assertIn("FAKE", o["_sample"])

    def test_validate_names_every_problem(self):
        with self.assertRaises(ValueError) as cm:
            offers.validate({"source": "facebook", "requirements": []})
        msg = str(cm.exception)
        for part in ("missing url", "source must be", "requirements: 3-5"):
            self.assertIn(part, msg)


class CvTest(unittest.TestCase):
    def setUp(self):
        self.base = cvmod.load_base(SAMPLES / "base-cv.json")

    def test_reorders_only(self):
        cv = cvmod.tailor(self.base, {"profile": "ai", "skills_first": ["Supabase"], "projects_order": ["webapp"]})
        self.assertEqual(cv["skills"][0], "Supabase")
        self.assertEqual(sorted(cv["skills"]), sorted(self.base["skills"]))
        self.assertEqual(cv["projects"][0]["id"], "webapp")
        self.assertEqual(len(cv["projects"]), len(self.base["projects"]))

    def test_cannot_add_a_skill_or_project(self):
        with self.assertRaises(ValueError):
            cvmod.tailor(self.base, {"profile": "ai", "skills_first": ["Kubernetes (10 years)"]})
        with self.assertRaises(ValueError):
            cvmod.tailor(self.base, {"profile": "ai", "projects_order": ["invented"]})

    def test_html_is_escaped(self):
        base = dict(self.base, about="<script>x</script>")
        page = cvmod.to_html(cvmod.tailor(base, {"profile": "it"}))
        self.assertNotIn("<script>", page)


class NotifyTest(unittest.TestCase):
    def test_dry_run_without_credentials(self):
        out = []
        n = Notifier(out=out.append)
        self.assertTrue(n.dry_run)
        self.assertTrue(n.send("hi", offer_key="useme:1")["dry_run"])
        self.assertIn("apply:useme:1", out[0])

    def test_keyboard_has_four_buttons(self):
        kb = keyboard("pracuj:9000000001")
        self.assertEqual(sum(len(r) for r in kb["inline_keyboard"]), 4)


class EndToEndTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name) / "work"

    def tearDown(self):
        self.tmp.cleanup()

    def test_run_twice(self):
        out = []
        r1 = run(SAMPLES / "inbox", self.work, SAMPLES / "base-cv.json", env_path=self.work / "none.env",
                 out=out.append)
        self.assertEqual(len(r1["sent"]), 2)
        self.assertEqual(len(r1["unsafe"]), 1)
        self.assertEqual(len(list((self.work / "cv").glob("*.html"))), 2)
        r2 = run(SAMPLES / "inbox", self.work, SAMPLES / "base-cv.json", env_path=self.work / "none.env",
                 out=out.append)
        self.assertEqual(r2["sent"], [])
        self.assertEqual(len(r2["skipped_seen"]), 3)

    def test_decisions(self):
        o = offers.load(SAMPLES / "inbox" / "2026-12-15-0800-1.json")
        key = ad_key(o["url"])
        dec = Decisions(self.work, Ledger(self.work / "seen.md"))
        self.assertIn("queued", dec.handle(f"apply:{key}", o))
        self.assertIn(o["url"], (self.work / "to-apply.md").read_text(encoding="utf-8"))
        for i in range(2):
            self.assertIn("later", dec.handle(f"later:{key}", o))
        self.assertIn("dropped", dec.handle(f"later:{key}", o))
        dec.handle(f"fix:{key}", o, note="salary too high")
        st = json.loads((self.work / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(st["fixes"][0]["note"], "salary too high")


if __name__ == "__main__":
    unittest.main()
