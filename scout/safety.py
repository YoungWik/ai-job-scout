"""A deterministic red-flag check that runs on the full ad text BEFORE an offer can reach the user.

The AI agent does the real safety work (reads the full ad, looks the employer up in a public company
register). This module is a second, boring line of defence: if any hard red flag is in the ad text,
the offer is dropped no matter what the model said. The full rulebook is in rules/scam-check.md.
"""
import re

# (reason, regex) - Polish and English wording, matched case-insensitively on the full ad text
RED_FLAGS = (
    ("asks the candidate for money", r"\b(op[łl]at[aęy]? (startow|wst[ęe]pn|rejestracyjn)|starter ?kit|pakiet startowy|"
                                     r"registration fee|upfront fee|pay (for|a) (training|course))"),
    ("contact moved to a messenger", r"\b(whats ?app|telegram|signal)\b"),
    ("commission only", r"(wy[łl][ąa]cznie prowizj|tylko prowizj|commission[- ]only|% od zlece[ńn])"),
    ("MLM / investment / crypto", r"\b(mlm|marketing sieciowy|inwestycj[aię]|crypto|kryptowalut|forex)\b"),
    ("money transfers / reshipping", r"(przelewy na konto|przyjmowanie przelew|przepak|reshipping|"
                                     r"testowanie kont bankowych|money mule)"),
    ("asks for ID or bank data early", r"(skan (dowodu|paszportu)|zdj[ęe]cie dowodu|dane karty|"
                                       r"numer karty|id scan|bank (login|details) before)"),
    ("earn-from-home bait", r"(zarabiaj (w domu|z domu|bez wychodzenia)|easy money|"
                            r"bez do[śs]wiadczenia.{0,40}(20|25|30) ?000)"),
)


def red_flags(text):
    """Every rule that the text breaks, as a list of reasons (empty = no hard red flag found)."""
    t = text or ""
    return [reason for reason, rx in RED_FLAGS if re.search(rx, t, re.I)]


def is_safe(offer, ad_text=""):
    """An offer is sendable only if the agent marked it OK, it carries proof (register link and note),
    and the ad text has no hard red flag. Returns (ok, reasons)."""
    reasons = []
    s = offer.get("safety") or {}
    if s.get("verdict") != "OK":
        reasons.append("agent verdict is not OK")
    if not str(s.get("url", "")).startswith("http") or not str(s.get("note") or "").strip():
        reasons.append("no proof of the employer (register link + note)")
    if not str(offer.get("company") or "").strip():
        reasons.append("anonymous ad: employer cannot be verified")
    reasons += red_flags(ad_text)
    return (not reasons), reasons
