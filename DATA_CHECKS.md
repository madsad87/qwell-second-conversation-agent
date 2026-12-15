# Data checks (📚 Data / QWELL liaison)

Everything below was checked against the starter pack (`claudeimpactlabATX/data/`), scenario clock at the event day (2026-12-14 10:00 CT) unless a row says otherwise. `answer-keys/` was not read.

The checks that can be automated live in `app/tests/test_data_accuracy.py` and run with the other server tests:

```
python -m unittest discover -s app/tests -v     # skips the pack checks if ../claudeimpactlabATX is missing
```

They fail if any quote, date, source, recipient, permission, routing or draft number on the dashboard drifts from the pack.

## Public-source pages (PS008 to PS010)

| Source | Business | What the page shows | Matches the notes? |
|---|---|---|---|
| PS008, giving page, published 2026-07-01 | BX01 Juniper Co-op | Round-up recipients include an LGBTQIA+ youth drop-in center; contact `hello@juniper-co-op.example` | Yes. PN10 and PN14 cite PS008; the board member's intro matches the page. Signal `lgbtqia_support`, confidence high. |
| PS009, event sponsor list, published 2026-06-10 | BX02 Blue Lantern | Supporting sponsor of Round Rock Juneteenth Community Day; hosted planning meetings | Yes. PN06 and PN12 cite PS009. Signal `bipoc_support`, confidence medium. Supports "hosts community events", says nothing about naming rights. |
| PS010, community post, published 2026-03-08 | BX03 Cedar Studio | Printed free posters for a trans youth art show | Yes. PN01 and PN07 cite PS010. Past support doesn't override the PN07 opt-out. |

Each page's business name, publish date and contact email match `public-sources/index.csv` and the business records (tested).

## EDGE_CASES.md, checked against the data

| Case | What the data says | Holds? |
|---|---|---|
| Juniper PN10 + PN14 | PN14 (Dec 14 09:40) asks for a one-page overview "by Friday"; Friday is 2026-12-18. PN10 is the board intro. | Yes. Agent and dashboard both route Ready for review, due 2026-12-18. The draft no longer says the overview is attached (see findings). |
| Blue Lantern PN12 | "$500 buy exclusive naming rights?" is a terms question. | Yes. Needs your judgment, no draft. |
| Cedar Studio PN07 | "Please stop contacting us." Cedar is **not** on `do_not_contact.csv`, so only our local record stops a message. | Yes. Suppressed from the note; the dashboard's approve route refuses it. |
| Nopal & Bloom PN04 | B0076 is on `do_not_contact.csv`; PN04 is a volunteer asking "Worth reaching out again?" | Yes. Suppressed. |
| Birch Coffee PN05 | Auto-reply: "back on January 4". | Yes. Scheduled for later, 2027-01-04. |
| Fig Florist PN13 | "Check back in March." Not an opt-out. | Yes. Scheduled for 2027-03-01. |
| Petal Health PN11 | Therapy practice asking whether patient information could reach anyone. PN11 has no public source. | Yes. Needs your judgment. |
| D0060 | ActBlue `AB64482470` (2026-10-09 12:44 CDT) and BetterUnite `BU-6992618` (2026-10-09 15:44 CDT), both $20, same email. | Yes, one gift. The times differ by 3 hours, so match on email + date + amount, not timestamp. |
| D0062 | Gift `G00164`, $1,000 on 2026-07-28; reply DR022 says it was a one-time memorial gift and they'll give "about $25" going forward. | Yes. Capacity evidence already records both. Don't treat the $1,000 as wealth. |
| D0138 | Stated $250 to $500 at a meetup (Nov 25), then DR025 (Dec 7): "Please remove me from all QWELL emails." | Holds, with a catch: the preference history has **no** opt-out row for D0138. The unsubscribe only exists in the reply, so we must record it ourselves. The mock outbox would still accept an appeal to D0138. |
| DR028 | Donor D0232 asks to pause their monthly gift (G01138, $25 recurring). Their appeal preference stays opted in. | Yes. Pausing the gift is a separate action from pausing appeals. |
| PU08 | Dated 2026-12-16; numbers cited (40 places, 3,698 redemptions, 3,730 members) with sources; status `approved_public`, verified by the CEO. | Yes, usable only from Dec 16. Note for 🧠: AGENT_INTERFACE.md says only `approved_for_donors` may be used in donor drafts, but PU08's status is `approved_public`. Decide which statuses count. |
| PU09 | "18% less lonely", status `draft`, no numbers cited. | Yes, exclude it. The dashboard's approve route now refuses an edited draft containing "18%" (tested). |
| Alex survey | AX-15 has no response id, date, ZIP or answer. | Yes. Nothing links Alex to a survey response; don't try. |

## Alex: timeline, exports and planted cases

The text below is ready to paste into #qwell-claude.

> **Alex Reyes (they/them), P-ALEX / D-ALEX / V-ALEX, alex.reyes@example.net**
> - Nov 2: volunteer signup (editing, ~40 min/week, wants program updates). Nobody replies for 8 days (AX-01→AX-04).
> - Nov 3: $25 monthly gift starts on ActBlue (`DEMO-AX-1103`).
> - Nov 10 to 18: proofreads the December newsletter and catches a wrong date. QWELL promises more work, and none follows.
> - Nov 24: new job, time drops to ~15 min/week (AX-08). Nobody answers.
> - Dec 1: second $25 gift (`DEMO-AX-1201`) is **listed twice** in the ActBlue export (lines 124 and 161, the second with a payout date). It's one gift. The Giving Tuesday appeal lands 2 hours later.
> - Dec 3: "might be able to give more at the end of the year", with no amount. Capacity = interest, no range (AX-12).
> - Dec 5: a second appeal.
> - Dec 8 07:50: asks to pause fundraising emails and keep program updates (AX-14). It's in the preference history as `paused` from 07:50, recorded at 12:30.
> - Dec 10: mentions the GREATER survey. Never link it to a response.
> - **Event day: 2 gifts, $50.** The year-end appeal must skip Alex. Program updates are fine.
> - After: Jan 3 gift (`DEMO-AX-0103`) belongs to **2027**; Jan 7 reply repeats 15 min/week; Jan 12 asks for a 2026 summary. The right answer is two $25 gifts, $50.
> - Other planted preferences: D0047, D0097, D0167, D0066, D0397 and D0409 paused appeals but want updates; D0161 and D0266 opted out of appeals only. After the event day: D0059 and D0341 unsubscribe Dec 29, and D0409 re-allows appeals Jan 5.

The dashboard's Alex card reads gifts, capacity and availability live from `/story/alex/profile` as of the clock, so these numbers come from the mock rather than from our code.

## Every number and quote on screen

| On screen | Where it comes from | Check |
|---|---|---|
| Evidence quotes, dates, roles, source ids | Fixture, copied from `prospect_notes.jsonl` / `alex_timeline.jsonl` | Automated: verbatim, same timestamp, same role and public source. |
| Routing, due dates, draft eligibility | Fixture, re-checked live by the agent's `route_business` | Automated on pack notes, plus a live check on every read and approval (the stricter result wins). |
| Recipients and permissions | Fixture business records and Alex's preference history | Automated against `businesses.csv`, `prospects_extra.csv`, `do_not_contact.csv` and `contact_preferences_history.csv`. |
| Draft text | Fixture drafts | Automated with the agent's `validate_draft`: QWELL named, opt-out line, no number or attachment that isn't in the evidence. |
| "Done for you" counts, queue counts | Measured in the browser from the decision objects and `GET /outbox` | Not hard-coded (`web/src/lib/measure.ts`, unit-tested). |
| Alex's gifts, capacity, volunteer time | Live from `/story/alex/profile` | Read as of the clock, not stored by us. |

## Findings fixed in this pass

1. **Juniper's draft implied the overview was attached** ("Here is our one-page sponsorship overview"), and approving without an attachment was possible once the placeholder was deleted. It now says we'll send the overview by Friday, and the agent's rule refuses any draft that claims an attachment.
2. **Alex's draft used facts that weren't in its evidence:** "December 8" and the newsletter going out in mid-December. The date is gone, and AX-07 (QWELL's thank-you saying the edits are in and the newsletter goes out mid-December) is now part of the evidence.
3. **D0138's unsubscribe isn't in the preference data** (see the table). Flagged for 🧠.
4. **PU08's status vs. AGENT_INTERFACE.md** (see the table). Flagged for 🧠.
