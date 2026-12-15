# Scam check: the rulebook

Fake job ads are common on general classifieds sites, and junior candidates are their main target.
In this showcase every offer passes two checks before it reaches the user:

1. **The AI agent** reads the full ad and applies this rulebook, including the employer check (below).
   The code then rejects any offer without proof of the employer (register link + note).
2. **A deterministic red-flag check** (`scout/safety.py`) scans the ad text for hard red flags and overrules
   the agent: if a rule fires, the offer is dropped even when the agent said "OK". This check is an addition
   of the showcase; it is not yet in the private version.

## Reject immediately if the ad...
| Red flag | Why |
|---|---|
| asks the candidate to pay anything (fee, paid course, "starter kit") | real employers do not charge candidates |
| moves contact to WhatsApp / Telegram / Signal | avoids traceable company channels |
| pays commission only, or "% of orders" | no real salary |
| mentions MLM, "investing", crypto, forex | classic recruitment scams |
| involves receiving transfers, reshipping parcels, "testing bank accounts" | money-mule schemes (a crime for the candidate) |
| asks for ID scans, bank or card data before an interview | identity theft |
| promises absurd pay for no experience | bait |
| is "earn from home" text without a real job description | bait |

## Verify the employer
- One web search for `"<company name>" KRS` (or NIP). A Polish company must appear in a public register
  (the national court register KRS, CEIDG, the VAT "white list", or register mirror sites).
- A foreign company: its local branch in the register, or its official site listing the same job.
- Reject on scam reports in the results.
- **No company name = cannot be verified = not sent.**
- Freelance platform gigs: payment held by the platform (escrow) is fine; still reject a gig that asks to
  move contact or payment outside the platform.

## Proof travels with the offer
Every offer carries `safety.note` (what was found, e.g. the register number) and `safety.url` (where).
An offer without proof is rejected by the code, not only by the prompt.
