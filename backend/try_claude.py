"""One real Claude draft for Juniper, checked by the guardrails, with tokens and cost.

    backend/.venv/bin/python backend/try_claude.py

Uses the same fixtures as the tests (synthetic pack notes). Nothing is saved or sent.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))

from service import load_env_local  # noqa: E402  (also loads .env.local)

# $ per million tokens, claude-sonnet-5-5 (Haiku 5.5 is 0.10 / 0.50; Opus 5.5 is 4 / 20)
PRICES = {"claude-sonnet-5-5": (2.0, 10.0), "claude-haiku-5-5": (0.10, 0.50), "claude-opus-5-5": (4.0, 20.0)}


def main():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("No ANTHROPIC_API_KEY. Put it in .env.local at the repo root (ANTHROPIC_API_KEY=...) and rerun.")
    try:
        from qwell_agent.drafting import ClaudeDrafter
    except ImportError as e:
        sys.exit(f"Run this with the venv Python (backend/.venv/bin/python): {e}")
    from fakes import FakeData
    from qwell_agent import guardrails
    from qwell_agent.routing import route_business

    data = FakeData()
    clock = data.get_clock()["now"]
    decision = route_business(data.get_business("BX01"), data.list_notes(clock, "BX01"), clock)
    note = next(n for n in data.notes if n["note_id"] == decision["evidence"][-1]["source_id"])

    drafter = ClaudeDrafter()
    made = drafter.draft(decision, note)
    problems = guardrails.validate_draft(made["body"], made["subject"], guardrails.allowed_facts(decision))

    print("Subject:", made["subject"], "\n")
    print(made["body"], "\n")
    print("Guardrail check:", "PASS" if not problems else f"FAIL {problems} (the pipeline would use the template instead)")
    u = made["usage"]
    pin, pout = PRICES.get(u["model"], (0, 0))
    cost = (u["input_tokens"] * pin + u["output_tokens"] * pout) / 1_000_000
    print(f"Model {u['model']}: {u['input_tokens']} in / {u['output_tokens']} out tokens = ${cost:.5f} for this draft")


if __name__ == "__main__":
    main()
