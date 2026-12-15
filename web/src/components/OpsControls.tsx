import { useState } from "react";
import { Download, Pause, Play, RefreshCw } from "lucide-react";
import { api } from "../api";
import { useDashboard } from "../lib/store";

const WORDS: Record<string, [string, string]> = {
  drafts: ["draft", "drafts"],
  approvals: ["approval", "approvals"],
  tasks: ["task", "tasks"],
  opt_outs: ["opt-out", "opt-outs"],
};

/** Summarizes a /process result in plain words, from the counts the agent returned. */
export function processSummary(created: Record<string, number> | undefined): string {
  const made = Object.entries(created ?? {}).filter(([, n]) => n > 0);
  if (!made.length) return "Ran it again. Nothing new was created: no duplicates.";
  return `Ran it again. Created ${made.map(([k, n]) => `${n} ${WORDS[k]?.[n === 1 ? 0 : 1] ?? k}`).join(", ")}.`;
}

/** Pause, run again and export. Only shown when the dashboard runs on the agent service. */
export function OpsControls() {
  const { payload, refresh, toast } = useDashboard();
  const [busy, setBusy] = useState(false);
  if (payload?.source !== "agent") return null;
  const paused = !!payload?.paused;

  const run = async (fn: () => Promise<void>) => {
    setBusy(true);
    try {
      await fn();
      await refresh();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="ops" role="group" aria-label="Agent controls">
      <p className="t-label">Agent controls</p>
      {paused && (
        <p className="t-small ops-paused" role="status">
          Paused. Nothing is processed or recorded until you resume.
        </p>
      )}
      <div className="ops-buttons">
        <button
          type="button"
          className="btn btn-ghost"
          disabled={busy}
          onClick={() =>
            run(async () => {
              const r = paused ? await api.resume() : await api.pause();
              toast(r.ok ? (paused ? "Resumed." : "Paused. Nothing will be recorded.") : "Couldn't reach the agent.");
            })
          }
        >
          {paused ? <Play aria-hidden="true" /> : <Pause aria-hidden="true" />}
          {paused ? "Resume" : "Pause"}
        </button>
        <button
          type="button"
          className="btn btn-ghost"
          disabled={busy || paused}
          onClick={() =>
            run(async () => {
              const r = await api.process();
              toast(r.ok ? processSummary(r.data.created) : (r.data.message ?? "Couldn't run it again."));
            })
          }
        >
          <RefreshCw aria-hidden="true" /> Run it again
        </button>
        <a className="btn btn-ghost" href="/api/export?format=csv" download="qwell-relationships.csv">
          <Download aria-hidden="true" /> Export CSV
        </a>
        <a className="btn btn-ghost" href="/api/export" download="qwell-relationships.json">
          <Download aria-hidden="true" /> Export JSON
        </a>
      </div>
    </div>
  );
}
