import { useMemo, useState } from "react";
import { useDashboard } from "../lib/store";
import { daysBetween, PURPOSES, permissionWords, shortDate, STAGE_WORDS } from "../lib/format";
import { StatusPill } from "./ui";
import type { Decision, Purpose } from "../types";

/** Filters match decisions, not demographics (SCALE.md). Each is computed from the decision objects. */
export const FILTERS: { id: string; label: string; test: (d: Decision, now: string | null) => boolean }[] = [
  { id: "all", label: "All", test: () => true },
  {
    id: "this_week",
    label: "Needs action this week",
    test: (d, now) =>
      !!now && !!d.due_date && d.routing !== "suppressed" && daysBetween(now, d.due_date) <= 7,
  },
  { id: "ready", label: "Ready to approve", test: (d) => d.routing === "ready_for_review" },
  { id: "judgment", label: "Needs your judgment", test: (d) => d.routing === "needs_judgment" },
  { id: "paused", label: "Appeals paused", test: (d) => d.contact_permissions?.fundraising_appeals === "paused" },
  {
    id: "opted_out",
    label: "Opted out",
    test: (d) =>
      d.routing === "suppressed" || Object.values(d.contact_permissions ?? {}).some((s) => s === "opted_out"),
  },
  {
    id: "quiet",
    label: "No contact in 90 days",
    test: (d, now) => {
      const last = lastContact(d);
      return !!now && (!last || daysBetween(last, now) > 90);
    },
  },
];

function lastContact(d: Decision): string | null {
  const dates = (d.evidence ?? []).map((e) => e.at || e.date).filter(Boolean).sort();
  return dates.length ? dates[dates.length - 1] : null;
}

export function filterRelationships(decisions: Decision[], filter: string, query: string, now: string | null) {
  const f = FILTERS.find((x) => x.id === filter) ?? FILTERS[0];
  const q = query.trim().toLowerCase();
  return decisions.filter(
    (d) =>
      f.test(d, now) &&
      (!q || d.name.toLowerCase().includes(q) || (d.next_action ?? "").toLowerCase().includes(q)),
  );
}

/** Read-only table over every relationship. Click a row to open its card. */
export function AllRelationships({ onOpen }: { onOpen: (id: string) => void }) {
  const { decisions, clock } = useDashboard();
  const now = clock?.now ?? null;
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");
  const rows = useMemo(() => filterRelationships(decisions, filter, query, now), [decisions, filter, query, now]);

  return (
    <section className="all-rel" aria-labelledby="all-rel-title">
      <h1 className="t-title" id="all-rel-title">
        All relationships
      </h1>
      <p className="t-small muted">Read-only. Every count here is computed from the same decisions as the queue.</p>
      <div className="all-rel-controls">
        <div className="all-rel-filters" role="group" aria-label="Filter relationships">
          {FILTERS.map((f) => {
            const n = filterRelationships(decisions, f.id, "", now).length;
            return (
              <button
                key={f.id}
                type="button"
                className={`chip ${filter === f.id ? "is-on" : ""}`}
                aria-pressed={filter === f.id}
                onClick={() => setFilter(f.id)}
              >
                {f.label} <span className="faint">{n}</span>
              </button>
            );
          })}
        </div>
        <input
          type="search"
          className="all-rel-search"
          placeholder="Search names or next actions"
          aria-label="Search relationships"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>
      <div className="all-rel-scroll">
        <table className="all-rel-table">
          <thead>
            <tr>
              <th scope="col">Name</th>
              <th scope="col">Status</th>
              <th scope="col">Stage</th>
              <th scope="col">Permissions</th>
              <th scope="col">Latest evidence</th>
              <th scope="col">Next action</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((d) => {
              const ev = d.evidence?.[d.evidence.length - 1];
              return (
                <tr key={d.relationship_id} onClick={() => onOpen(d.relationship_id)} className="all-rel-row">
                  <td>
                    <button type="button" className="link-button" onClick={() => onOpen(d.relationship_id)}>
                      {d.name}
                    </button>
                    <div className="t-small faint">{d.type}</div>
                  </td>
                  <td>
                    <StatusPill routing={d.routing} short />
                  </td>
                  <td className="t-small">{STAGE_WORDS[d.stage] ?? d.stage}</td>
                  <td className="t-small">
                    {(Object.entries(d.contact_permissions ?? {}) as [Purpose, string][]).map(([p, s]) => (
                      <div key={p}>
                        {PURPOSES[p] ?? p}: {permissionWords(s).text}
                      </div>
                    ))}
                  </td>
                  <td className="t-small">
                    {ev ? (
                      <>
                        “{ev.quote}” <span className="faint">({shortDate(ev.at || ev.date)}, {ev.source_id})</span>
                      </>
                    ) : (
                      <span className="faint">None</span>
                    )}
                  </td>
                  <td className="t-small">
                    {d.next_action ?? <span className="faint">None</span>}
                    {(d.owner || d.due_date) && (
                      <div className="faint">
                        {d.owner ?? ""}
                        {d.owner && d.due_date ? " · " : ""}
                        {d.due_date ? shortDate(d.due_date) : ""}
                      </div>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {!rows.length && <p className="t-small muted">No relationships match this filter.</p>}
      </div>
    </section>
  );
}
