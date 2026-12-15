import { useEffect, useState } from "react";
import { api } from "../api";
import { useDashboard } from "../lib/store";
import type { CostReport } from "../types";
import { measure } from "../lib/measure";
import { digest } from "../lib/digest";
import { OpsControls } from "./OpsControls";
import { dayDate, dueWords, greeting, scenarioTime } from "../lib/format";
import type { Routing } from "../types";

/** Briefing: what needs you, what's due next, what was prevented, and what was done for you. */
export function Overview({ onShow }: { onShow: (r: Routing) => void }) {
  const { decisions, outbox, clock, payload } = useDashboard();
  const m = measure(decisions, outbox);
  const dueText = m.dueNext ? dueWords(m.dueNext.due_date, clock?.now) : null;
  const dueSoon = dueText && !dueText.startsWith("Back") ? dueText : null;
  const asks: string[] = [];
  if (m.toApprove.length) asks.push(`${m.toApprove.length} ${m.toApprove.length === 1 ? "draft" : "drafts"} to approve`);
  if (m.judgment.length) asks.push(`${m.judgment.length} ${m.judgment.length === 1 ? "decision" : "decisions"} only you can make`);

  const stats: { label: string; value: number | null; hint?: string }[] = [
    { label: "Notes and replies read", value: m.records },
    { label: "Relationships reviewed", value: m.relationships },
    { label: "Drafts prepared", value: m.drafts },
    { label: "Outreach suppressed", value: m.suppressed.length, hint: "No message generated" },
    { label: "Approved into the outbox", value: m.outboxRecorded, hint: "Recorded, never sent" },
    { label: "Refused by the outbox", value: m.outboxRefused },
  ];
  if (payload?.metrics?.duplicates_prevented != null)
    stats.push({ label: "Duplicate gifts caught", value: payload.metrics.duplicates_prevented, hint: "Counted once" });
  if (payload?.metrics?.preferences_reconciled != null)
    stats.push({ label: "Preferences reconciled", value: payload.metrics.preferences_reconciled });

  return (
    <section className="overview" aria-labelledby="overview-title">
      <p className="t-small faint overview-asof">
        {scenarioTime(clock?.now)}
        {payload?.source === "fixture" && (
          <span
            className="overview-sample"
            title="Decision objects come from app/data/decisions.fixture.json until the service layer is connected"
          >
            {" "}
            · sample decisions
          </span>
        )}
      </p>
      <h1 className="t-display" id="overview-title">
        {greeting(clock?.now)}, Clayton.
      </h1>
      <p className="overview-lead">
        {asks.length ? `${asks.join(" and ")}.` : "Nothing needs you right now."}
        {m.dueNext && (
          <>
            {" "}
            Next due: <strong>{m.dueNext.next_action}</strong> for {m.dueNext.name},{" "}
            {dayDate(m.dueNext.due_date)}
            {dueSoon ? ` (${dueSoon.toLowerCase()})` : ""}.
          </>
        )}
      </p>
      {m.suppressed.length > 0 && (
        <p className="overview-protected t-small muted">
          Protected from another ask:{" "}
          <button type="button" className="link-button" onClick={() => onShow("suppressed")}>
            {m.suppressed.map((d) => d.name).join(", ")}
          </button>
        </p>
      )}

      <details className="digest">
        <summary>
          <span className="t-label">Read-aloud digest</span>
        </summary>
        <div className="digest-body">
          {digest(decisions).map((line) => (
            <p key={line}>{line}</p>
          ))}
          <button
            type="button"
            className="link-button t-small"
            onClick={() => navigator.clipboard?.writeText(digest(decisions).join(" "))}
          >
            Copy digest
          </button>
        </div>
      </details>

      <details className="done">
        <summary>
          <span className="t-label">Done for you</span>
          <span className="t-small faint">
            {m.relationships} {m.relationships === 1 ? "relationship" : "relationships"} reviewed · {m.drafts}{" "}
            {m.drafts === 1 ? "draft" : "drafts"} prepared
          </span>
        </summary>
        <p className="t-small faint done-note">Measured from what the system did at this scenario time. Nothing here is typed in.</p>
        <dl className="done-grid">
          {stats.map((s) => (
            <div key={s.label}>
              <dt className="t-small muted">{s.label}</dt>
              <dd>
                <span className="done-n">{s.value ?? "—"}</span>
                {s.hint && <span className="t-small faint"> {s.hint}</span>}
              </dd>
            </div>
          ))}
        </dl>
        <CostNote />
      </details>
      <OpsControls />
    </section>
  );
}

const MODEL_NAMES: Record<string, string> = {
  "claude-haiku-5-5": "Claude Haiku 5.5",
  "claude-sonnet-5-5": "Claude Sonnet 5.5",
  "claude-opus-5-5": "Claude Opus 5.5",
};

/** What a real Claude drafting pass cost, from app/measure_cost.py. Shows nothing until it has been run. */
function CostNote() {
  const [report, setReport] = useState<CostReport | null>(null);
  useEffect(() => {
    let live = true;
    api.cost().then((r) => {
      if (live && r.ok && r.data.models) setReport(r.data);
    });
    return () => {
      live = false;
    };
  }, []);
  if (!report) return null;
  return (
    <div className="done-cost" data-testid="cost-note">
      <p className="t-label">What drafting costs with Claude</p>
      <ul>
        {report.models.map((m) => {
          const tokens = Math.round(m.mean_tokens_per_run.input + m.mean_tokens_per_run.output);
          return (
            <li key={m.model} className="t-small">
              <strong>{MODEL_NAMES[m.model] ?? m.model}</strong>: ${m.mean_cost_per_run_usd.toFixed(4)} per run, about{" "}
              {tokens.toLocaleString()} tokens. {m.drafts_passing_guardrails} of {m.drafts} drafts passed the rules; the
              rest fall back to the plain template.
            </li>
          );
        })}
      </ul>
      <p className="t-small faint">
        Measured {new Date(report.measured_at).toLocaleDateString()} with real API calls. One run: {report.what_one_run_is}
      </p>
    </div>
  );
}
