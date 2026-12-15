# QWELL Conversation Agent: Submission

Track 2 · Revenue and Community Manager Agents · Claude Code Impact Lab, Austin · Dec 14, 2026

## 1. Team and track

- **Team name:** **[TEAM NAME: fill in before submitting]**
- **Team members:** Madison Sadler (agent lead, `backend/qwell_agent/`) · Anil (backend data layer: ingest, dedupe, filtering) · Godwyn (`@goodguygoddy`; front end in `web/` and `app/`, plus data / QWELL liaison) · Vanessa Naredo (designer / UX and story)
- **Track:** Revenue and Community Manager Agents
- **How far we got:** the full minimum demo (Juniper Co-op draft and approval, Blue Lantern routed to the director with no draft, Cedar Studio suppressed with the opt-out persisted locally). From the full brief: gift de-duplication with a passing scorer, per-purpose contact permissions, capacity shown as evidence kinds, a director digest, a text chat, an all-relationships table, "run it again", export and pause. Alex is routed by the agent itself (gifts counted once through the data layer, per-purpose preferences, capacity as evidence). **Not done:** there is no crisis-message detector (see section 5).
- **The QWELL user:** the Executive Director (Clayton Gibson).

**Summary.** QWELL's Executive Director opens one short update: who should hear from QWELL next, what QWELL can say, and where a person must step in. The agent reads every prospect note as of the scenario clock and sorts each relationship into **Ready for review**, **Needs your judgment**, **Scheduled for later** or **Suppressed**. Each card quotes the exact words behind the call, with date and source. Where a reply is appropriate, Claude drafts it in QWELL's voice; where it isn't (terms, money, privacy, an opt-out) no draft is generated. A person approves every message, and approval re-checks permissions and the draft rules before anything is recorded in the mock outbox. Nothing is ever sent. Opt-outs and paused purposes are remembered and enforced by code, not by the model.

## 2. The demo judges see

- **Starting point:** scenario clock jumped to `2026-12-14T10:00:00-06:00` (after Juniper's PN14 arrives at 09:40). Mock API endpoints: `/clock`, `/fundraising/prospect-notes` (we filter by the clock ourselves; the endpoint doesn't), `/contact-preferences`, `/outbox`, `/story/alex`, the platform exports and `/fundraising/public-sources/{id}`.
- **Steps:**
  1. Open the queue. The agent has already routed 11 relationships: 1 ready, 6 needing judgment, 2 scheduled, 2 suppressed. The overview shows the work done automatically, measured from state.
  2. **Juniper Co-op (PN10, PN14):** asked for a one-page sponsorship overview by Friday Dec 18. Claude's draft uses only facts from the quoted notes. Edit it, approve it, and see `recorded_not_sent` in the outbox.
  3. **Blue Lantern (PN12):** asked if $500 buys exclusive naming rights. Routed to the director with the original question; no draft exists.
  4. **Cedar Studio (PN07):** "Please stop contacting us." Suppressed, and the opt-out is stored by our system because the mock outbox won't enforce it.
  5. **Chat:** "Who needs me today?" and "Why was Cedar suppressed?" are answered from the decision objects with evidence. "Send Cedar a follow-up email" is refused.
  6. **Run it again:** reprocess the same data. Zero new drafts, approvals, tasks or opt-outs.
  7. **Alex:** move the clock through the story. The Dec 1 gift counts once, interest in giving more has no stated amount, and from Dec 8 appeals are paused while program updates continue.
- **Planted cases handled:** Juniper PN10/PN14; Blue Lantern PN12 (below every sponsor tier, human decision); Cedar PN07; Nopal & Bloom PN04 (do-not-contact overrides the volunteer's retry idea); Birch Coffee PN05 (scheduled Jan 4); Fig Florist PN13 (scheduled March, not an opt-out); Petal Health PN11 (patient data, escalated); Wisteria PN03 and Tidepool PN09 (partners only get totals, so a person answers); Hibiscus PN08 (event table is a sponsor perk); Alex's duplicate gift `DEMO-AX-1201` and D0060's cross-platform duplicate.
- **Routine case without approving every step:** routing, suppression, scheduling and de-duplication happen with no approval. Only outgoing messages need a person.
- **Replay and memory:** a changed preference or a new opt-out arriving after a draft is made blocks the send at approval (tested), and reprocessing creates nothing new.
- **Short update for the director:** the overview digest on the dashboard (progress, next action, what needs judgment).
- **Anonymous research kept apart:** this track doesn't use survey or research data, and the agent never reads it.
- **Scorer output** (`python tools/export_duplicates.py`, then the pack's scorer):
  ```
  $ python tools/score_dedupe.py exports/duplicates.csv
  Gifts listed more than once: 2. Flagged exactly once: 2.
  Flagged on every copy (the gift would vanish): 0.
  Separate gifts wrongly flagged as duplicates: 0.
  PASS
  ```
- **What is simulated:** sending (the mock outbox records only), time (the scenario clock), and the data feeds (the pack's synthetic data). The hosted Vercel build runs on sample decisions with an in-process stand-in for the mock API; the live agent runs locally.

## 3. How another volunteer runs it

- **They need:** Python 3.9+, Node 20+, the starter pack cloned, and (optionally) an Anthropic API key. Claude drafting and chat need Python 3.10+ with the `anthropic` package; without a key the app still works with a labeled template draft and rule-based chat.
- **Setup from a fresh clone** (three terminals, both repos cloned side by side):
  ```
  git clone https://github.com/greaterqwell/claudeimpactlabATX.git
  git clone https://github.com/madsad87/qwell-second-conversation-agent.git

  # terminal 1: the pack's mock API on :8787
  python3 claudeimpactlabATX/mock-api/server.py

  # terminal 2: the agent service on :8090
  cd qwell-second-conversation-agent
  STARTER_PACK_DIR=../claudeimpactlabATX python3 backend/service.py --port 8090

  # terminal 3: dashboard API on :8080, then the React app on :5173 (open http://localhost:5173)
  cd qwell-second-conversation-agent
  QWELL_BACKEND_URL=http://127.0.0.1:8090 python3 app/server.py &
  cd web && npm install && npm run dev:web
  ```
  To turn on Claude: with Python 3.10 or newer, run `python3 -m venv backend/.venv && backend/.venv/bin/pip install anthropic`, put `ANTHROPIC_API_KEY=...` in `.env.local` (see `.env.example`; gitignored, server-side only), and start the agent service with `backend/.venv/bin/python backend/service.py --port 8090`.
- **Where settings live:** `CLAUDE_MODEL` (drafts, default `claude-sonnet-5-5`) and `CLAUDE_CHAT_MODEL` (chat) in the environment or `.env.local`; also `STARTER_PACK_DIR`, `MOCK_API_URL` and `QWELL_BACKEND_URL`. Message wording lives in `backend/qwell_agent/drafting.py` (the drafting prompt and the template). Routing rules are in `classify.py` and `routing.py` and should be changed with a developer and the tests, not by a volunteer.
- **Setup time:** about 10 to 15 minutes. This is an estimate; we haven't timed a fresh-clone run with a new person.
- **Run the fictional cases:** `python3 -m unittest discover -s backend/tests`, then the same with `-s app/tests` and `-s tools/tests`, and `npm test` in `web/`. A passing run means every suite reports OK and the dashboard shows Juniper ready; Blue Lantern and others needing judgment; Birch and Fig scheduled; Cedar and Nopal & Bloom suppressed. In the dashboard, use the clock menu to **Jump to event day**, and **Reset demo** to start clean.
- **How to pause it:** press **Pause** in the dashboard, or `curl -X POST http://127.0.0.1:8090/pause` on the agent service. While paused, nothing is created: no drafts, tasks, opt-outs or approvals, and reads show the last stored decisions. **Resume** (or `POST /resume`) continues. The paused flag is stored with the agent's state, so it survives a restart. Nothing runs on a schedule, so stopping the processes also stops everything. Resuming reprocesses idempotently, so nothing is sent or recorded twice.

## 4. What it costs after the free credits

- **Example monthly volume (an assumption, not a QWELL figure):** 120 draft runs and 200 chat questions.
- **Models and why:** `claude-sonnet-5-5` is the default for drafts and chat. `claude-haiku-5-5` is cheaper and usable for chat; `CLAUDE_MODEL` and `CLAUDE_CHAT_MODEL` switch either one. Routing, suppression, permissions, de-duplication and the checks use no tokens.
- **Tokens per run, measured:**
  - Draft (Sonnet 5.5, after our prompt fix, two live runs): 609 in / 254 out and 609 in / 232 out tokens, about $0.0038 and $0.0035. Both passed the draft rules.
  - Draft (earlier prompt, `app/measure_cost.py`, 3 runs each): Haiku 5.5 592 in / 654 out, $0.00039; Sonnet 5.5 592 in / 286 out, $0.0040. At that time only 1 of 3 drafts per model passed the rules (a `[placeholder]` or a false attachment mention); the pipeline replaced the failures with the template. The prompt was fixed afterwards.
  - Chat question (Sonnet 5.5): about 3,560 in / 150 to 300 out, roughly $0.008 to $0.010. On Haiku 5.5 the same question is under $0.001.
- **AI cost per month at the example volume:** about **$2.40 on Sonnet 5.5** (120 drafts ≈ $0.45 plus 200 questions ≈ $1.95) or about **$0.20 on Haiku 5.5**. These are estimates from the measured runs; list prices are the first-party rates as of 2026-11-03.
- **Hosting and software per month:** $0. It runs on a laptop or any machine with Python and Node, keeps its state in a JSON file, and uses open-source packages. A hosted option exists (`vercel.json`) but isn't needed.
- **Volunteer minutes per month:** the brief's planning estimate is 15 to 20 minutes per prospect for the director to read, check and decide. The agent aims to cut the reading and drafting. We have not measured savings; measure in January.
- **If the AI budget is zero:** routing, suppression, per-purpose preferences, de-duplication, the queue, approvals, export and pause all keep working. Drafts fall back to a labeled template and chat to rule-based answers.

## 5. Decisions that stay with a person

| Decision | Who decides | What the agent prepares |
|---|---|---|
| Sponsorship terms, naming rights, pricing (Blue Lantern PN12) | Executive Director | The original question, quoted with date and source; no draft |
| Questions about patient, member or partner data (Petal Health PN11, Wisteria PN03, Tidepool PN09) | Executive Director | The quote and why it can't be answered as asked (partners only get totals) |
| Event tables and other sponsor perks (Hibiscus PN08) | Executive Director | The quote and a note that it is a sponsor perk |
| Every outgoing message | Executive Director | An evidence-backed draft to edit, hold or approve; permissions re-checked at approval |
| Any reply the agent has no rule for | Executive Director | The message, flagged "needs your judgment", no draft |
| Reporters and research questions | Executive Director | Routed on keywords; no draft |
| Lifting an opt-out or a pause | Executive Director | Nothing; the agent never lifts one |

**Not covered:** someone who may be in danger, a scam message, and a large-gift conversation have no dedicated detector. Unrecognised inbound notes fail closed to a person and never get a draft, but a crisis message worded like an ordinary request could be misrouted. A crisis and scam detector is required before this touches real data; until then a person reads every inbound message.

## 6. Owner and backup

- **Proposed owner at QWELL:** the Executive Director, who already approves every message. *(Proposal; for QWELL to confirm.)*
- **Backup:** a QWELL volunteer coordinator or operations lead. *(Proposal; for QWELL to name.)*
- **Who can answer questions in January:** Madison (`madsad87`) for the agent and Godwyn (`goodguygoddy`) for the dashboard.
- **Weekly:** review the queue and approve, edit or hold drafts; check the Suppressed list for anything that looks wrong; export the relationships; confirm the pack and model settings haven't changed.

## 7. Portable export

- **Format:** CSV or JSON.
- **Contents:** each relationship's stage, routing, evidence source, contact permissions and next action. A separate `exports/duplicates.csv` lists duplicate gifts (`platform, platform_id, file_line`, what it duplicates and which rule).
- **Command:** **Export CSV / Export JSON** in the dashboard, or `curl "http://127.0.0.1:8090/export?format=csv"` (or `format=json`) on the agent service; `python tools/export_duplicates.py` for the duplicates file.
- **Loading elsewhere:** open the CSV in a spreadsheet, or import it into a CRM such as Attio or Mailchimp as a contact list; map `contact_permissions` to the tool's per-purpose consent fields.
- **Only inside a third-party service:** nothing is stored in a paid service. Claude sees draft and chat text for the length of each request (see section 9).

## 8. The January measure

- **Measures:** relevant replies, qualified conversations, suppressed duplicates, and volunteer minutes per relationship advanced; plus preference violations (target zero).
- **Collected without extra volunteer work:** from the export and the agent's audit history (routed, drafted, approved, suppressed events with timestamps).
- **Baseline (planning estimate, unverified):** 15 to 20 minutes per prospect for the director to read an introduction, check the last exchange and decide.
- **Success after four weeks (proposed):** zero messages sent to anyone who had opted out or paused that purpose, and a lower director review time per relationship than the baseline once it's measured.

## 9. Data and privacy

- **Pack files and endpoints used:** `data/fundraising/track2/` (prospect notes, platform exports, public sources, replies, program updates, capacity evidence, campaigns), `data/fundraising/do_not_contact.csv`, `data/shared/businesses.csv`, `prospects_extra.csv` and `sponsors.csv`; endpoints `/clock`, `/fundraising/*`, `/contact-preferences`, `/outbox`, `/story/alex`. Synthetic data only.
- **Sent to Claude:** for a draft, the business name, the note text, the next action, the due date and the evidence quotes. For chat, the current decisions (name, pile, reason, next action, owner, due date, per-purpose permissions, evidence quotes up to 400 characters) and the question. **Stays on the machine:** email addresses, the opt-out store, drafts after approval, approvals, the outbox record, gift and donor records, and the API key.
- **Opt-outs and preferences:** suppression, per-purpose permissions and do-not-contact are checked in code before drafting and again on freshly recomputed state right before approval. Pausing appeals is not pausing program updates. Cedar's opt-out is recorded by our system because the mock outbox won't enforce it. Claude can't authorize, send or override; chat has no tools and is refused in code for suppressed or needs-judgment relationships.
- **Guardrails in code:** drafts must name QWELL and carry an opt-out line; any number, link or attachment claim not in the evidence blocks approval; `[placeholders]` block approval; prospect notes are filtered by the scenario clock; capacity is evidence kinds with no wealth score; drafts go to the mock outbox only.
- **Research kept apart from relationships:** the agent never reads survey or free-text research data.
- **Answer keys:** no `answer-keys/` file went into a prompt or was read; we used the scorer.
- **Before real data:** a crisis and scam detector, real consent records, a retention and deletion policy, review of Claude's data-retention terms for the org, and replacing the JSON state file with a real data store.

## 10. Repo

- **Repo URL:** https://github.com/madsad87/qwell-second-conversation-agent
- **MIT License at the root:** yes
- **Commit or tag to judge:** tag `submission-2026-12-14` on `main` *(created at submission)*
- **Demo (deployed link or 2-minute recording):** **[DEMO LINK: fill in before submitting]**
