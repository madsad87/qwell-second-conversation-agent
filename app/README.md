# Director dashboard (🎨 front-end lane)

The Executive Director's screen: "Who needs you today?" Four piles, quoted evidence on every card, a draft edit / approve / hold flow into the mock outbox, Alex's live scorecard with the scenario clock, and a text chat panel. Built to DESIGN.md (QWELL / GREATER app tokens, Plus Jakarta Sans, pills, icon + words for every status).

No build step and no dependencies: plain HTML, CSS and ES modules, served by a Python 3.9+ standard-library server.

## Run it

You need the starter pack's mock API running first:

```
cd claudeimpactlabATX
python mock-api/server.py                # http://127.0.0.1:8787
```

Then, from this repo:

```
python app/server.py                     # http://127.0.0.1:8080
```

Open http://127.0.0.1:8080. The scenario clock starts at Nov 2, when nothing has happened yet, so press **Jump to event day, 10 am** (or pick a time in the clock menu at the top). **Reset demo** clears approvals, empties the mock outbox and puts the clock back to Nov 2.

Settings are read from the environment, then `.env.local`, then `.env`. The dashboard needs no API key; nothing is sent to the browser.

| Variable | Default | What it does |
|---|---|---|
| `MOCK_API_URL` | `http://127.0.0.1:8787` | Starter-pack mock API |
| `QWELL_BACKEND_URL` | unset | The service layer, once it exists. When set, decisions, approve/hold and chat go to it instead of the fixture. |
| `PORT` | `8080` | Dashboard port (or `--port`) |

## Tests

```
python -m unittest discover -s app/tests -v
```

The tests run the dashboard server against a fake mock API, so they don't need the starter pack.

## How it fits the contract

- Every view reads the same CONTRACT.md decision objects from `GET /api/decisions`. Until the service layer is connected, they come from `app/data/decisions.fixture.json`: exact quotes from the pack's prospect notes and Alex's timeline, routed per EDGE_CASES.md, with placeholder drafts. The page labels them "Sample decisions".
- Decisions and evidence are filtered by the scenario clock, so a note doesn't show before it exists.
- Approving goes through `POST /api/decisions/{id}/approve`, which refuses anything that isn't ready for review and draft eligible, re-checks contact preferences right before recording, and is idempotent (approving twice records one outbox item). The browser can't write to the outbox any other way. This is a fail-closed stand-in for the guardrail engine, not a replacement for it.
- "Completed automatically" counts are computed from the decision objects and `GET /outbox` at render time. Nothing is typed in.

### Fields the dashboard uses beyond CONTRACT.md

Proposed additions for the service layer to return (they're in the fixture today):

- `subtitle`: one line under the name.
- `evidence[].at`, `evidence[].from_role`, `evidence[].public_source`: exact time (for clock filtering), who said it, and the related public-source page.
- `visible_from`: the time the decision first exists.
- `outreach`: `{to, channel, purpose, related_id}` for an approved draft.
- `draft`: `{subject, body, checks[]}`.
- `outbox`: `{id, status, at, warnings[]}` after approval.

### Service-layer routes the dashboard will call when `QWELL_BACKEND_URL` is set

`GET /decisions` → `{decisions: [...]}` · `POST /decisions/{id}/approve` `{subject, body}` · `POST /decisions/{id}/hold` `{note}` · `POST /chat` `{question}` → `{answer, evidence[], relationship_id?}`
