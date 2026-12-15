import { useState } from "react";
import {
  ArrowLeft,
  Search,
  ListChecks,
  LockKeyhole,
  History as HistoryIcon,
  Scale,
  CalendarClock,
  ShieldBan,
  PauseCircle,
  MousePointerClick,
  ExternalLink,
} from "lucide-react";
import { useDashboard } from "../lib/store";
import { PURPOSES, ROUTING, STAGE_WORDS, dayDate, permissionWords, shortDate, dueWords } from "../lib/format";
import { latestEvidence } from "../lib/measure";
import { api } from "../api";
import { Avatar, Pill, Quote, SectionTitle, StatusPill } from "./ui";
import { DraftEditor } from "./DraftEditor";
import { AlexChanges, AlexProfile } from "./AlexProfile";
import type { Decision, Evidence } from "../types";

export function DetailPane() {
  const { selectedId, find, select } = useDashboard();
  const d = selectedId ? find(selectedId) : undefined;

  if (!selectedId) {
    return (
      <div className="detail-placeholder">
        <MousePointerClick aria-hidden="true" />
        <p className="t-label">Pick someone from the list</p>
        <p className="t-small muted">You'll see their exact words, what happens next, and any draft waiting for you.</p>
      </div>
    );
  }
  if (!d) {
    return (
      <div className="detail-placeholder">
        <p className="t-label">Not in today's queue</p>
        <p className="t-small muted">This relationship isn't visible at the current scenario time.</p>
        <button type="button" className="btn btn-ghost" onClick={() => select(null)}>
          Back to the queue
        </button>
      </div>
    );
  }
  // key: reset local state (tabs, edits) when switching relationships
  return <Detail key={d.relationship_id} d={d} />;
}

function Detail({ d }: { d: Decision }) {
  const { select } = useDashboard();
  const isAlex = d.relationship_id === "P-ALEX";
  const [alexTab, setAlexTab] = useState<"message" | "profile">("message");

  return (
    <article className="detail" aria-labelledby="detail-name">
      <button type="button" className="btn btn-quiet detail-back" onClick={() => select(null)}>
        <ArrowLeft aria-hidden="true" /> Back to the queue
      </button>

      <header className="detail-head">
        <Avatar id={d.relationship_id} name={d.name} large />
        <div className="detail-head-text">
          <h2 className="t-title" id="detail-name">
            {d.name}
          </h2>
          {d.subtitle && <p className="t-small muted">{d.subtitle}</p>}
          <div className="detail-pills">
            <StatusPill routing={d.routing} />
            <Pill tone="neutral">{STAGE_WORDS[d.stage] ?? d.stage}</Pill>
          </div>
        </div>
      </header>
      <p className="detail-reason">{d.decision_reason}</p>

      {isAlex && <AlexChanges />}

      {isAlex && (
        <div className="segmented" role="tablist" aria-label="Alex">
          <button
            type="button"
            role="tab"
            aria-selected={alexTab === "message"}
            className={alexTab === "message" ? "is-selected" : ""}
            onClick={() => setAlexTab("message")}
          >
            Program update
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={alexTab === "profile"}
            className={alexTab === "profile" ? "is-selected" : ""}
            onClick={() => setAlexTab("profile")}
          >
            Relationship
          </button>
        </div>
      )}

      {isAlex && alexTab === "profile" ? (
        <div className="card">
          <AlexProfile decision={d} />
        </div>
      ) : (
        <>
          <ActionBlock d={d} />
          <div className="card">
            <EvidenceSection d={d} />
            <NextSteps d={d} />
            {!isAlex && <Permissions d={d} />}
            <HistorySection d={d} />
          </div>
        </>
      )}
    </article>
  );
}

function ActionBlock({ d }: { d: Decision }) {
  const { clock, refresh, toast } = useDashboard();
  if (d.routing === "ready_for_review" && d.draft_eligible) return <DraftEditor d={d} />;

  const hold = async () => {
    const r = await api.hold(d.relationship_id);
    toast(r.ok ? `${d.name} is on hold.` : "Couldn't put this on hold.");
    await refresh();
  };

  if (d.routing === "needs_judgment") {
    const ev = latestEvidence(d);
    return (
      <div className="card action-card">
        <div className="callout tone-judgment">
          <Scale aria-hidden="true" />
          <div>
            <p className="t-label">This is your call. No draft was generated.</p>
            <p className="t-small">Read their exact words, then reply yourself or tell the agent lead your answer.</p>
          </div>
        </div>
        {ev && (
          <div className="action-question">
            <p className="t-eyebrow">What they asked</p>
            <Quote ev={ev} />
          </div>
        )}
        <div className="action-row">
          {d.approval_status === "held" ? (
            <Pill tone="neutral" icon={PauseCircle}>
              On hold
            </Pill>
          ) : (
            <button type="button" className="btn btn-ghost" onClick={hold}>
              <PauseCircle aria-hidden="true" /> Hold for later
            </button>
          )}
        </div>
      </div>
    );
  }
  if (d.routing === "scheduled_later") {
    return (
      <div className="card action-card">
        <div className="callout tone-scheduled">
          <CalendarClock aria-hidden="true" />
          <div>
            <p className="t-label">
              Comes back {d.due_date ? dayDate(d.due_date) : "later"}
              {d.due_date && clock ? ` · ${dueWords(d.due_date, clock.now)}` : ""}
            </p>
            <p className="t-small">Not now, and not a no. Nothing is sent until then.</p>
          </div>
        </div>
      </div>
    );
  }
  return (
    <div className="card action-card">
      <div className="callout tone-suppressed">
        <ShieldBan aria-hidden="true" />
        <div>
          <p className="t-label">Protected. Nothing will be drafted or sent.</p>
          <p className="t-small">The opt-out is honored for every purpose, whatever anyone suggests later.</p>
        </div>
      </div>
    </div>
  );
}

function EvidenceSection({ d }: { d: Decision }) {
  const items = [...d.evidence].sort((a, b) => (b.at ?? b.date).localeCompare(a.at ?? a.date));
  return (
    <section className="section" aria-labelledby="ev-title">
      <SectionTitle icon={Search} id="ev-title">
        Evidence
      </SectionTitle>
      {items.map((ev) => (
        <EvidenceItem key={ev.source_id} ev={ev} />
      ))}
    </section>
  );
}

function EvidenceItem({ ev }: { ev: Evidence }) {
  const [source, setSource] = useState<string | null>(null);
  const load = async () => {
    if (!ev.public_source) return;
    setSource("Loading…");
    const r = await api.publicSource(ev.public_source);
    setSource(
      r.ok
        ? [r.data.title, r.data.published && shortDate(r.data.published), r.data.source_type].filter(Boolean).join(" · ")
        : "Couldn't load this source.",
    );
  };
  return (
    <Quote ev={ev}>
      {ev.public_source && (
        <>
          {" · "}
          {source ? (
            <span>
              {ev.public_source}: {source}
            </span>
          ) : (
            <button type="button" className="link-button" onClick={load}>
              public source {ev.public_source} <ExternalLink aria-hidden="true" className="inline-icon" />
            </button>
          )}
        </>
      )}
    </Quote>
  );
}

function NextSteps({ d }: { d: Decision }) {
  return (
    <section className="section" aria-labelledby="next-title">
      <SectionTitle icon={ListChecks} id="next-title">
        What happens next
      </SectionTitle>
      <dl className="kv">
        <div>
          <dt>Next action</dt>
          <dd>{d.next_action ?? "None. Nothing will be sent."}</dd>
        </div>
        <div>
          <dt>Owner</dt>
          <dd>{d.owner ?? "—"}</dd>
        </div>
        <div>
          <dt>Due</dt>
          <dd>{d.due_date ? dayDate(d.due_date) : "No date"}</dd>
        </div>
      </dl>
    </section>
  );
}

function Permissions({ d }: { d: Decision }) {
  return (
    <section className="section" aria-labelledby="perm-title">
      <SectionTitle icon={LockKeyhole} id="perm-title">
        Contact permissions
      </SectionTitle>
      <p className="t-small faint section-note">Per purpose. Pausing one leaves the others alone.</p>
      <ul className="perm-list">
        {(Object.keys(PURPOSES) as (keyof typeof PURPOSES)[]).map((k) => {
          const w = permissionWords(d.contact_permissions[k]);
          return (
            <li key={k}>
              <span>{PURPOSES[k]}</span>
              <Pill tone={w.tone}>{w.text}</Pill>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

const EVENT_WORDS: Record<string, string> = {
  routed: "Sorted",
  drafted: "Draft prepared",
  approved: "Approved",
  held: "Put on hold",
  suppressed: "Suppressed",
};

function HistorySection({ d }: { d: Decision }) {
  if (!d.audit_history.length) return null;
  return (
    <section className="section" aria-labelledby="hist-title">
      <SectionTitle icon={HistoryIcon} id="hist-title">
        What the system did
      </SectionTitle>
      <AgentCheckLine d={d} />
      <ol className="history">
        {d.audit_history.map((h, i) => (
          <li key={i}>
            <span className="t-small faint history-date">{shortDate(h.at)}</span>
            <span>
              <strong>{EVENT_WORDS[h.event] ?? h.event}</strong> by {h.by === "person" ? "you" : "the system"}
              {h.detail ? <span className="muted">: {h.detail}</span> : null}
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}

/** One line saying whether the agent's own rules, re-run just now, agree with this card. */
function AgentCheckLine({ d }: { d: Decision }) {
  const c = d.agent_check;
  if (!c) return null;
  let text: string;
  if (c.unavailable) {
    text = "Couldn't re-check this with the agent's rules just now, so approval is off until it can.";
  } else if (c.agrees) {
    text = "Re-checked just now against the latest notes with the agent's rules: same result.";
  } else {
    const theirs = c.routing ? ROUTING[c.routing]?.label ?? c.routing : "a different state";
    text = `The agent's rules say "${theirs}" (${c.decision_reason ?? "no reason given"}). The stricter of the two is shown.`;
  }
  return (
    <p className="t-small muted agent-check" data-testid="agent-check">
      {text}
    </p>
  );
}
