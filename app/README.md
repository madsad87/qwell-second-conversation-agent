# Director dashboard (🎨 front-end lane)

The Executive Director's screen: "Who needs you today?" A briefing, the four piles as tabs, and a detail pane with exact quoted evidence, the draft edit / approve / hold flow into the mock outbox, Alex's live relationship view with the scenario clock, and a text chat drawer. Built to DESIGN.md: QWELL / GREATER app tokens, Plus Jakarta Sans, pills, and an icon plus words for every status.

Two parts:

- **`web/`**: the React + TypeScript app (Vite).
- **`app/server.py`**: a small Python 3.9+ standard-library API that the app talks to. It proxies the starter-pack mock API, holds the fail-closed approve route, and serves the production build. Until the service layer lands, it also serves sample decisions.

## Run it

Start the starter pack's mock API first:

```
cd claudeimpactlabATX
python mock-api/server.py                # http://127.0.0.1:8787
```

Then, from this repo (Node 20+ and Python 3.9+):

```
cd web
npm install
npm run dev                              # API on :8080 + app on http://localhost:5173
```

Open http://localhost:5173. The scenario clock starts at Nov 2, before anything has happened. Press **Jump to event day**, or use the clock menu in the top bar. The clock menu also has **Reset demo**, which clears approvals, empties the mock outbox and moves the clock back to Nov 2.

To serve the app without Vite, run `npm run build` in `web/`, then `python app/server.py` and open http://127.0.0.1:8080.

Settings are read from the environment, then `.env.local`, then `.env`. The dashboard needs no API key, and nothing secret reaches the browser.

| Variable | Default | What it does |
|---|---|---|
| `MOCK_API_URL` | `http://127.0.0.1:8787` | Starter-pack mock API |
| `QWELL_BACKEND_URL` | unset | The service layer, once it exists. When set, decisions, approve/hold and chat go to it instead of the sample data. |
| `PORT` | `8080` | API port (or `--port`) |

## Tests

```
cd web; npm test                         # vitest: counts, formatting, Alex view model, chat drawer
python -m unittest discover -s app/tests -v   # API: visibility, fail-closed approval, idempotency, proxy
```

## How it fits the contract

- Every view reads the same CONTRACT.md decision objects from `GET /api/decisions`.
  - Until the service layer is connected, they come from `app/data/decisions.fixture.json`. It holds exact quotes from the pack's prospect notes and Alex's timeline, routed per EDGE_CASES.md, with placeholder drafts.
  - The page labels these "sample decisions".
- Decisions and evidence are filtered by the scenario clock, so a note doesn't show before it exists.
- Approving goes through `POST /api/decisions/{id}/approve`. This route is a fail-closed stand-in for the guardrail engine, not a replacement for it. It refuses to record when:
  - the item isn't ready for review and draft-eligible;
  - the item isn't visible yet;
  - the draft still has a `[placeholder]`;
  - contact preferences can't be confirmed, or have changed since the draft was made. They are re-checked right before recording.

  Approving twice records one outbox item. The browser can't write to the outbox any other way.
- The briefing and "Done for you" counts are computed from the decision objects and `GET /outbox` at render time. Nothing is typed in.

### Fields the dashboard uses beyond CONTRACT.md

Proposed additions for the service layer to return (they're in the sample data today):

- `subtitle`: one line under the name.
- `evidence[].at`, `evidence[].from_role`, `evidence[].public_source`: the exact time (for clock filtering), who said it, and the related public-source page.
- `visible_from`: the time the decision first exists.
- `outreach`: `{to, channel, purpose, related_id}` for an approved draft.
- `draft`: `{subject, body, checks[]}`.
- `outbox`: `{id, status, at, warnings[]}` after approval.

### Service-layer routes the dashboard will call when `QWELL_BACKEND_URL` is set

- `GET /decisions` → `{decisions: [...]}`
- `POST /decisions/{id}/approve` with `{subject, body}`
- `POST /decisions/{id}/hold` with `{note}`
- `POST /chat` with `{question}` → `{answer, evidence[], relationship_id?}`
