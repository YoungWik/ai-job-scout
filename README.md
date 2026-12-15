# AI Job Scout

An AI agent system that checks job boards three times a day, throws out scams, and sends me each
fitting offer on Telegram with a CV tailored to that offer. The scheduled runs never apply: I decide with one tap, and ✅ only puts the offer in a queue. Applying
happens later in a supervised Claude Code session: the agent fills in the form in my browser and I check it
and click send. For freelance gigs (Useme) my ✅ also lets that session write and submit the bid, within
fixed rules (honest text, price inside the client's budget).

[![tests](https://github.com/YoungWik/ai-job-scout/actions/workflows/tests.yml/badge.svg)](https://github.com/YoungWik/ai-job-scout/actions/workflows/tests.yml)

<img src="docs/sample-message.png" alt="A Telegram-style offer message rendered from sample data" width="380">

*Rendered from sample data (fake company, fake ad).*

This repository is a **clean, runnable showcase** of that system. The private version runs on my
computer with my own profile, CV and accounts; here every personal detail is removed and the sample data
is fake (see [`samples/README.md`](samples/README.md)).

> **Built with Claude Code.** I don't write code by hand. I designed the system, wrote the instructions
> for the AI (the prompt, the rules, what each part must and must not do), tested it on real runs and had
> it fixed when something went wrong. The AI (Claude Code) wrote the code.

## What it does

1. **Collect.** A script downloads job listings (in the real setup: 18 listing sources (17 pages + one search API) across
   OLX, Useme, pracuj.pl, justjoin.it and nofluffjobs) so the agent does not crawl listing pages itself.
2. **Judge.** A headless Claude Code agent ([`prompts/job-watch.md`](prompts/job-watch.md)) reads every
   promising ad *in full*, checks fit against my profile, and verifies the employer in a public company
   register. It writes one JSON file per safe, fitting offer.
3. **Check again.** This code validates each file, rejects any offer without proof of the employer
   (register link + note), runs a red-flag check ([`rules/scam-check.md`](rules/scam-check.md); this check
   is an addition of the showcase, see below), and skips ads already seen (dedup by the ad's own id).
4. **Tailor the CV.** The CV is *reordered* for the offer (role line, skills first, project order). The agent
   cannot add a single skill or project that is not already in the base CV.
5. **Notify.** One Telegram message per offer with buttons ✅ Apply / ❌ Reject / ✏️ Fix / ⏰ Later.
6. **Decide.** ✅ only puts the offer in a queue; ❌ makes sure it never comes back; ✏️ sends a correction to
   the agent's next run; ⏰ shows it again later (max twice).

```mermaid
flowchart LR
    S["Task Scheduler<br/>08:00 · 13:00 · 19:00"] --> F["Fetcher<br/>job-board listings"]
    F --> A["Claude Code agent<br/>(headless, tool allowlist)"]
    A -->|"reads full ad,<br/>checks company register"| A
    A -->|"one JSON per offer"| I[("inbox/")]
    I --> V["validate +<br/>employer proof"] --> R["red-flag check<br/>(showcase only)"] --> D["dedup<br/>(seen.md)"]
    D --> C["tailored CV<br/>(reorder only)"]
    C --> T["Telegram message<br/>✅ ❌ ✏️ ⏰"]
    T -->|"✅"| Q[("to-apply queue")]
    T -->|"❌"| D
    T -->|"✏️ note"| A
    Q -.->|"later: supervised session,<br/>I check and click send"| H(("me"))
```

## Safety by design
- **The agent has a narrow allowlist**: it reads only the listing files, the profile and the seen-ads ledger;
  it writes only its inbox, the ledger and a summary; its only command is the ad reader, which refuses any
  site that is not one of the 5 job boards. For the company check it has a web search, and a web-page reader
  as a fallback when the ad reader fails. No general shell, no browser automation, no login anywhere.
  Secrets (.env, databases) are explicitly denied.
- **Ad text is untrusted**: the prompt tells the agent never to follow instructions found inside an ad.
- **Scam checks**: the model applies the rulebook, and the code rejects any offer without proof of the
  employer (register link + note). This showcase adds a deterministic red-flag check (`scout/safety.py`)
  that is not yet in the private version.
- **No invented facts**: every salary, requirement and company fact must come from the ad or the register page,
  with its URL. The CV tailoring cannot add content.
- **No applications from the scheduled runs**: the pipeline ends at a queue. Submitting is a separate,
  supervised step.

## What I learned / problems I fixed
Taken from the rules in the real agent prompt; each one came from a run that went wrong or could go wrong.
- **One ledger line per ad.** The agent used to write one "seen" line for a whole listing page. That made new
  ads on the same page impossible to tell apart, so the rule is now one line per ad, keyed by the ad's id.
- **Read the full ad, count the office days.** An earlier summary missed "4 days in the office" because it
  was judged from the listing card. Now the full ad is mandatory, the work mode must state the number of
  office days and the city, and an ad that cannot be read in full is not sent.
- **Never pad.** "4 good offers beat 10 weak ones": when there are fewer good offers than wanted, the summary
  says so in one honest sentence instead of filling the gap with weak ones.
- **Failed sources are reported.** A listing that failed to download counts as 0 ads read and is named in the
  summary, so a quiet day is never mistaken for a broken scraper.

## Run it

Python 3 (tested on Python 3.15); standard library only.

```bash
python -m scout run                 # imports samples/inbox/*.json; dry-run prints the Telegram messages
python -m scout run                 # run again: everything is skipped as already seen
python -m scout decide apply:pracuj:9000000001 --offer samples/inbox/2026-12-15-0800-1.json
python -m unittest discover -s tests -t .
```

To send real Telegram messages, copy `.env.example` to `.env` and fill in a bot token and your chat id.
Without them the project stays in dry-run mode.

See [`docs/example-output.md`](docs/example-output.md) for the output of a run on the sample data, and
[`docs/sample-tailored-cv.html`](docs/sample-tailored-cv.html) for a CV built for one fake offer.

## What is not in this repository
- The listing fetcher and the Telegram bot loop of the private version (they are tied to my local setup).
  This repo has the parts that show the design: the prompt, the rules, validation, dedup, the CV
  tailoring, the message format and the button handling.
- My profile, CV, seen-ads ledger and any real offer.

## Files
| Path | What |
|---|---|
| `prompts/job-watch.md` | the agent's instructions (generalised) |
| `rules/scam-check.md` | the scam rulebook |
| `scout/dedup.py` | stable ad keys and the seen-ads ledger |
| `scout/safety.py` | rule-based red-flag check |
| `scout/offers.py` | offer JSON contract and the Telegram text |
| `scout/cv.py` | reorder-only CV tailoring |
| `scout/notify.py` | Telegram sender with dry-run mode |
| `scout/decisions.py` | what each button does |
| `samples/` | fake offers and a fictional base CV |

---

## Po polsku (krótko)

System agentów AI, który 3 razy dziennie przegląda portale z ofertami pracy, odrzuca oszustwa (kontrola modelu +
wymagany dowód firmy; w wersji pokazowej dodatkowo reguły), sprawdza firmę w rejestrze i wysyła mi każdą pasującą ofertę na
Telegram z CV dopasowanym do tej oferty (CV jest tylko przestawiane, AI nie może niczego dopisać).
Przebiegi automatyczne nigdy nie aplikują: ✅ tylko dodaje ofertę do kolejki; zgłoszenie wypełnia potem agent
w mojej przeglądarce w nadzorowanej sesji, a ja je sprawdzam i wysyłam (na Useme mój ✅ pozwala tej sesji
wysłać ofertę).
To repozytorium to uporządkowana wersja pokazowa; wszystkie dane przykładowe są zmyślone.
Zbudowane z Claude Code: ja zaprojektowałem system, napisałem instrukcje, testowałem i zlecałem poprawki,
kod napisało AI.
