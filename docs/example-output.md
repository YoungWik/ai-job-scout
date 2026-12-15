# Example output (SAMPLE DATA ONLY)

> Everything below was produced by `python -m scout run` on the **fake** offers in `samples/inbox/`.
> The companies, ads, register entries and salaries are invented; the links are fake and return 404.
> Dry-run mode: nothing was sent anywhere.

## Telegram messages (what the user sees)

```text
💼 Junior IT Support Specialist (remote)
🏢 Firma Demo Przykładowa sp. z o.o. (FAKE) — FAKE: register entry 0000000000 shown only as an example
   🔎 https://example.org/register/0000000000
💰 6 000–7 000 PLN gross/month (sample) · employment contract, full time
📍 fully remote, Poland
🗓 apply by: 2027-01-15
Requirements:
✅ Windows 10/11 install and setup
🟡 basic networking (LAN, VPN)
❌ Microsoft Intune
💡 Salary to put in the form (suggestion): 6 300 PLN gross
👉 first-line support, training provided
🔗 https://www.pracuj.pl/praca/demo-junior-it-support,oferta,9000000001
📄 tailored CV: work/cv/firma-demo-przyk-adowa-sp-z-o-o-fake-junior-it-support-specia.html

Buttons: [✅ Apply] [❌ Reject] [✏️ Fix] [⏰ Later]
```

```text
💼 Junior AI Automation Specialist
🏢 Demo Automation Example (FAKE) — FAKE: official site shown only as an example
   🔎 https://example.com/careers
💰 5 500–7 500 PLN net/month B2B (sample) · B2B
📍 remote, 1 office day a month, Kraków
Requirements:
🟡 n8n or Make
✅ prompt writing for LLMs
✅ English B2
💡 Salary to put in the form (suggestion): 6 000 PLN net B2B
👉 AI automation, remote
🔗 https://justjoin.it/job-offer/fake-sample-co-junior-ai-automation
📄 tailored CV: work/cv/demo-automation-example-fake-junior-ai-automation-spe.html

Buttons: [✅ Apply] [❌ Reject] [✏️ Fix] [⏰ Later]
```

## Ledger `work/seen.md`

```text
2026-12-15 17:13 | SHOWN | https://www.pracuj.pl/praca/demo-junior-it-support,oferta,9000000001
2026-12-15 17:13 | SHOWN | https://justjoin.it/job-offer/fake-sample-co-junior-ai-automation
2026-12-15 17:13 | REJECTED: asks the candidate for money, contact moved to a messenger, earn-from-home bait | https://www.olx.pl/oferta/praca/praca-zdalna-sample-CID4-IDfake01.html
```

## Run result

```json
{
  "sent": [
    "pracuj:9000000001",
    "jj:fake-sample-co-junior-ai-automation"
  ],
  "skipped_seen": [],
  "unsafe": [
    {
      "key": "olx:IDfake01",
      "reasons": [
        "asks the candidate for money",
        "contact moved to a messenger",
        "earn-from-home bait"
      ]
    }
  ],
  "invalid": []
}
```
