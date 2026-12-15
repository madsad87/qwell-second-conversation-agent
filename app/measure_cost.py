"""Measure what a real Claude drafting pass costs, and save it for the dashboard and SUBMISSION.md.

    C:\\Users\\james\\.venvs\\qwell\\Scripts\\python.exe app/measure_cost.py            # Haiku 5.5 + Sonnet 5.5, 3 runs each
    python app/measure_cost.py --models claude-haiku-5-5 --runs 1

Each run is one full drafting pass for the minimum demo: the agent routes every planted business on the
starter pack's prospect notes (event day, 10:00), and Claude drafts only for the relationships the agent
marks draft-eligible (Juniper). Every draft is checked by the agent's own validate_draft rules, exactly as
the pipeline does. Token counts come from the API's `usage`; prices are the published per-million-token
rates in PRICES below (USD, first-party API).

Needs the `anthropic` SDK (Python 3.10+) and ANTHROPIC_API_KEY in the environment, .env.local or .env.
Writes app/data/cost_report.json. Synthetic data only; nothing is sent anywhere but the Claude API.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
REPO_DIR = APP_DIR.parent
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(REPO_DIR / "backend"))

import server  # noqa: E402  (load_env_files)
from qwell_agent import guardrails  # noqa: E402
from qwell_agent.drafting import ClaudeDrafter  # noqa: E402
from qwell_agent.routing import local_opt_out_from, notes_as_of, route_business  # noqa: E402

# USD per million tokens, first-party Claude API (input, output). Source: Anthropic model pricing table.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
}
PRICES_AS_OF = "2026-11-03"
EVENT_DAY = "2026-12-14T10:00:00-06:00"
OUT = APP_DIR / "data" / "cost_report.json"


def demo_relationships(pack: Path) -> list[tuple[dict, list[dict]]]:
    """(business, notes) for every business in the dashboard fixture, from the starter pack's own files."""
    notes = [json.loads(line) for line in (pack / "data/fundraising/track2/prospect_notes.jsonl")
             .read_text(encoding="utf-8").splitlines() if line.strip()]
    fixture = json.loads((APP_DIR / "data" / "decisions.fixture.json").read_text(encoding="utf-8"))["decisions"]
    out = []
    for d in fixture:
        b = d.get("business")
        if b:
            out.append((b, [n for n in notes if n["business_id"] == b["business_id"]]))
    return out


def one_pass(drafter: ClaudeDrafter, relationships) -> dict:
    """Route everything, draft only where allowed, validate every draft. Returns tokens and outcomes."""
    tokens_in = tokens_out = 0
    drafts = []
    started = time.perf_counter()
    for business, notes in relationships:
        visible = notes_as_of(notes, EVENT_DAY)
        decision = route_business(business, visible, EVENT_DAY, local_opt_out_from(visible))
        if not decision["draft_eligible"]:
            continue
        ok, why = guardrails.check_can_draft(decision, local_opt_out_from(visible), bool(business.get("on_dnc_list")))
        if not ok:
            continue
        trigger = next(n for n in visible if n["note_id"] == decision["evidence"][-1]["source_id"])
        made = drafter.draft(decision, trigger)
        usage = made["usage"]
        tokens_in += usage["input_tokens"]
        tokens_out += usage["output_tokens"]
        problems = guardrails.validate_draft(made["body"], made["subject"], guardrails.allowed_facts(decision))
        drafts.append({"relationship_id": business["business_id"], "subject": made["subject"],
                       "passed_guardrails": not problems, "problems": problems,
                       "input_tokens": usage["input_tokens"], "output_tokens": usage["output_tokens"]})
    return {"input_tokens": tokens_in, "output_tokens": tokens_out, "drafts": drafts,
            "seconds": round(time.perf_counter() - started, 2), "relationships_routed": len(relationships)}


def cost(model: str, tokens_in: int, tokens_out: int) -> float:
    pin, pout = PRICES[model]
    return tokens_in / 1e6 * pin + tokens_out / 1e6 * pout


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--models", nargs="+", default=["claude-haiku-5-5", "claude-sonnet-5-5"])
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--pack", default=os.environ.get("QWELL_PACK_DIR") or str(REPO_DIR.parent / "claudeimpactlabATX"))
    args = ap.parse_args(argv)

    server.load_env_files()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY is not set (environment, .env.local or .env). Nothing measured.")
        return 2
    relationships = demo_relationships(Path(args.pack))

    report = {"measured_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
              "scenario_clock": EVENT_DAY, "prices_usd_per_million_tokens": PRICES, "prices_as_of": PRICES_AS_OF,
              "what_one_run_is": "Route the 7 planted businesses with the agent's rules; Claude drafts only for "
                                 "draft-eligible ones (Juniper); every draft checked by validate_draft.",
              "models": []}
    for model in args.models:
        drafter = ClaudeDrafter(model=model)
        runs = []
        for i in range(args.runs):
            r = one_pass(drafter, relationships)
            r["cost_usd"] = round(cost(model, r["input_tokens"], r["output_tokens"]), 6)
            runs.append(r)
            print(f"{model} run {i + 1}: {r['input_tokens']} in / {r['output_tokens']} out tokens, "
                  f"${r['cost_usd']:.6f}, {r['seconds']}s, drafts passing guardrails: "
                  f"{sum(d['passed_guardrails'] for d in r['drafts'])}/{len(r['drafts'])}")
        drafts = [d for r in runs for d in r["drafts"]]
        report["models"].append({
            "model": model,
            "runs": runs,
            "mean_tokens_per_run": {"input": statistics.mean(r["input_tokens"] for r in runs),
                                    "output": statistics.mean(r["output_tokens"] for r in runs)},
            "mean_cost_per_run_usd": round(statistics.mean(r["cost_usd"] for r in runs), 6),
            "drafts": len(drafts),
            "drafts_passing_guardrails": sum(d["passed_guardrails"] for d in drafts),
        })
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {OUT.relative_to(REPO_DIR)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
