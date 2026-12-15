# Agent layer (Madison)

Routing, guardrails and language for the QWELL Conversation Agent. Pure Python standard library; runs on Python 3.9+.
Claude drafting and chat are optional: they need the `anthropic` SDK on Python 3.10+ and `ANTHROPIC_API_KEY` in `.env.local` or `.env`.
Run the service with that Python (for example a venv: `.venv\Scripts\python backend/service.py`); it prints whether drafts and chat use Claude.
Without a key or the SDK everything runs with a labeled template drafter and rule-based chat. Chat policy refusals are always decided in code.

- `qwell_agent/classify.py` deterministic note classification (fails closed)
- `qwell_agent/routing.py` notes -> CONTRACT.md decision object
- `qwell_agent/guardrails.py` opt-out / do-not-contact checks, draft validation
- `qwell_agent/drafting.py` Claude + template drafters
- `qwell_agent/pipeline.py` `process_business`, `approve_draft`; talks only to the data interface in `../AGENT_INTERFACE.md`
- `tests/` run against `tests/fakes.py` (an in-memory stand-in for the data layer) and real synthetic pack notes

```
python3 -I -m unittest discover -s tests -v     # run from backend/
```

## Run the agent service (connects to Godwin's dashboard)

```
python mock-api/server.py                    # in the starter pack: mock API on :8787
python3 backend/service.py --port 8090       # this agent service (needs STARTER_PACK_DIR if the pack isn't at ../starter-pack)
QWELL_BACKEND_URL=http://127.0.0.1:8090 python3 app/server.py     # dashboard API, now backed by the agent
cd web && npm run dev:web                     # React app (proxies /api to :8080)
```

Routes the service exposes (what `app/server.py` forwards): `GET /decisions`, `POST /decisions/{id}/approve`,
`POST /decisions/{id}/hold`, `POST /chat`, `POST /reset`, `GET /health`.

`qwell_agent/stopgap_data.py` is a temporary data layer (mock API over HTTP + a JSON state file). Anil's data layer replaces it:
implement the same methods and pass it to `Service(...)` in `backend/service.py`.

Demo clock: advance the mock past 09:40 on 2026-12-14 (e.g. jump to 10:00) or Juniper's PN14 has not arrived yet.
`POST /reset` clears the agent's local state (opt-outs, drafts, approvals); the dashboard's reset also needs to call it
(see the PR notes).
