# Agent layer (Madison)

Routing, guardrails and language for the QWELL Conversation Agent. Pure Python standard library; runs on Python 3.9+.
Claude drafting is optional (`ClaudeDrafter` needs the `anthropic` SDK on Python 3.10+ and `ANTHROPIC_API_KEY` in `.env.local`);
without a key everything runs with a labeled template drafter.

- `qwell_agent/classify.py` deterministic note classification (fails closed)
- `qwell_agent/routing.py` notes -> CONTRACT.md decision object
- `qwell_agent/guardrails.py` opt-out / do-not-contact checks, draft validation
- `qwell_agent/drafting.py` Claude + template drafters
- `qwell_agent/pipeline.py` `process_business`, `approve_draft`; talks only to the data interface in `../AGENT_INTERFACE.md`
- `tests/` run against `tests/fakes.py` (an in-memory stand-in for the data layer) and real synthetic pack notes

```
python3 -I -m unittest discover -s tests -v     # run from backend/
```
