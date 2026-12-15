import { useRef, type KeyboardEvent } from "react";
import { Send, PauseCircle, ChevronRight } from "lucide-react";
import { useDashboard } from "../lib/store";
import { ROUTING, ROUTING_ORDER, dueWords } from "../lib/format";
import { Avatar, Pill, ROUTING_ICON } from "./ui";
import type { Decision, Routing } from "../types";

interface Props {
  tab: Routing;
  onTab: (r: Routing) => void;
}

/** The four routing states as tabs, each a list of relationships. */
export function QueueList({ tab, onTab }: Props) {
  const { decisions } = useDashboard();
  const tabRefs = useRef<(HTMLButtonElement | null)[]>([]);
  const groups = Object.fromEntries(ROUTING_ORDER.map((r) => [r, decisions.filter((d) => d.routing === r)])) as Record<
    Routing,
    Decision[]
  >;

  const onKey = (e: KeyboardEvent, i: number) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    const next = (i + (e.key === "ArrowRight" ? 1 : ROUTING_ORDER.length - 1)) % ROUTING_ORDER.length;
    onTab(ROUTING_ORDER[next]);
    tabRefs.current[next]?.focus();
  };

  const items = groups[tab];
  return (
    <section className="queue" aria-label="Queue">
      <div className="tabs" role="tablist" aria-label="Queue by status">
        {ROUTING_ORDER.map((r, i) => {
          const Icon = ROUTING_ICON[r];
          const selected = r === tab;
          return (
            <button
              key={r}
              ref={(el) => {
                tabRefs.current[i] = el;
              }}
              type="button"
              role="tab"
              id={`tab-${r}`}
              aria-selected={selected}
              aria-controls={`panel-${r}`}
              tabIndex={selected ? 0 : -1}
              className={`tab tab-${ROUTING[r].tone} ${selected ? "is-selected" : ""}`}
              onClick={() => onTab(r)}
              onKeyDown={(e) => onKey(e, i)}
            >
              <Icon aria-hidden="true" />
              <span className="tab-label">{ROUTING[r].label}</span>
              <span className="tab-count" aria-label={`${groups[r].length} ${groups[r].length === 1 ? "item" : "items"}`}>
                {groups[r].length}
              </span>
            </button>
          );
        })}
      </div>
      <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`} className="tabpanel">
        <p className="t-small faint tabpanel-blurb">{ROUTING[tab].blurb}</p>
        {items.length ? (
          <ul className="rows">
            {items.map((d) => (
              <Row key={d.relationship_id} d={d} />
            ))}
          </ul>
        ) : (
          <p className="rows-empty t-small muted">Nothing here right now.</p>
        )}
      </div>
    </section>
  );
}

function Row({ d }: { d: Decision }) {
  const { selectedId, select, clock } = useDashboard();
  const selected = selectedId === d.relationship_id;
  let meta = null;
  if (d.approval_status === "approved")
    meta = (
      <Pill tone="ready" icon={Send}>
        In outbox
      </Pill>
    );
  else if (d.approval_status === "held")
    meta = (
      <Pill tone="neutral" icon={PauseCircle}>
        On hold
      </Pill>
    );
  else if (d.due_date && d.routing !== "suppressed") meta = <span className="t-small muted">{dueWords(d.due_date, clock?.now)}</span>;

  return (
    <li>
      <button
        type="button"
        className={`row ${selected ? "is-selected" : ""}`}
        aria-current={selected ? "true" : undefined}
        onClick={() => select(d.relationship_id)}
      >
        <Avatar id={d.relationship_id} name={d.name} />
        <span className="row-main">
          <span className="row-top">
            <span className="t-label row-name">{d.name}</span>
            {meta}
          </span>
          <span className="t-small muted row-reason">{d.next_action ?? d.decision_reason}</span>
        </span>
        <ChevronRight aria-hidden="true" className="row-chevron" />
      </button>
    </li>
  );
}
