import { CalendarClock, PlugZap } from "lucide-react";
import { useDashboard, EVENT_DAY_DEMO_TIME } from "../lib/store";
import { scenarioTime } from "../lib/format";

export function LoadingState() {
  return (
    <div className="state" aria-busy="true" aria-label="Loading today's queue">
      <div className="skeleton" style={{ height: 40, width: 320 }} />
      <div className="skeleton" style={{ height: 24, width: 480, marginTop: 12 }} />
      <div className="skeleton" style={{ height: 320, marginTop: 32 }} />
    </div>
  );
}

export function EmptyState() {
  const { clock, moveClock } = useDashboard();
  return (
    <div className="state state-center">
      <div className="state-icon tone-scheduled">
        <CalendarClock aria-hidden="true" />
      </div>
      <h1 className="t-display">Nothing has arrived yet</h1>
      <p className="t-body muted state-copy">
        It's {scenarioTime(clock?.now)} in the scenario. None of today's notes or replies exist yet. Move the clock to
        event day to see who needs you.
      </p>
      <button type="button" className="btn btn-primary" onClick={() => moveClock(EVENT_DAY_DEMO_TIME)}>
        Jump to event day
      </button>
    </div>
  );
}

export function OfflineState({ detail }: { detail?: string | null }) {
  return (
    <div className="state state-center">
      <div className="state-icon tone-suppressed">
        <PlugZap aria-hidden="true" />
      </div>
      <h1 className="t-display">Can't reach the mock API</h1>
      <p className="t-body muted state-copy">Start it from the starter pack, then reload this page.</p>
      <code className="state-code">python mock-api/server.py</code>
      {detail && <p className="t-small faint">{detail}</p>}
    </div>
  );
}
