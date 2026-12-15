import { useEffect, useRef, useState, type RefObject } from "react";
import { Clock3, ChevronDown, MessageCircle, RotateCcw, Check } from "lucide-react";
import { useDashboard, EVENT_DAY_DEMO_TIME } from "../lib/store";
import { scenarioTime } from "../lib/format";

interface Props {
  chatOpen: boolean;
  onToggleChat: () => void;
  chatToggleRef: RefObject<HTMLButtonElement | null>;
}

export function TopBar({ chatOpen, onToggleChat, chatToggleRef }: Props) {
  return (
    <header className="topbar">
      <a className="brand" href="#/" aria-label="QWELL Conversation Agent, home">
        <img src="/qwell-logo.png" alt="" width={28} height={28} />
        <span className="brand-text">
          <span className="brand-org">QWELL</span>
          <span className="brand-product">Conversation Agent</span>
        </span>
      </a>
      <div className="topbar-actions">
        <ClockMenu />
        <button
          ref={chatToggleRef}
          type="button"
          className={`btn ${chatOpen ? "btn-dark" : "btn-ghost"}`}
          aria-expanded={chatOpen}
          aria-controls="chat-drawer"
          onClick={onToggleChat}
        >
          <MessageCircle aria-hidden="true" />
          <span className="hide-sm">Ask</span>
        </button>
      </div>
    </header>
  );
}

function ClockMenu() {
  const { clock, moveClock, resetDemo } = useDashboard();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  if (!clock) {
    return (
      <span className="pill tone-suppressed" title="Start it with: python mock-api/server.py">
        <Clock3 aria-hidden="true" /> Mock API offline
      </span>
    );
  }

  const now = new Date(clock.now).getTime();
  const jumps = [
    { name: "Event day, 10 am", to: EVENT_DAY_DEMO_TIME, what: "Juniper's reply has just arrived. The demo starts here." },
    ...clock.suggested_jumps
      .filter((j) => j.name !== "start" && j.name !== "event_day")
      .map((j) => ({ name: humanJump(j.name), to: j.to, what: j.what_you_see ?? "" })),
  ].sort((a, b) => new Date(a.to).getTime() - new Date(b.to).getTime());

  return (
    <div className="clock" ref={ref}>
      <button
        type="button"
        className="btn btn-ghost clock-button"
        aria-haspopup="true"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
      >
        <Clock3 aria-hidden="true" />
        <span>
          <span className="sr-only">Scenario time: </span>
          {scenarioTime(clock.now)}
        </span>
        <ChevronDown aria-hidden="true" />
      </button>
      {open && (
        <div className="clock-menu card" role="menu" aria-label="Move the scenario clock">
          <p className="t-eyebrow clock-menu-head">Scenario clock · only moves forward</p>
          {jumps.map((j) => {
            const past = new Date(j.to).getTime() <= now;
            return (
              <button
                key={j.to}
                type="button"
                role="menuitem"
                className="clock-item"
                disabled={past}
                onClick={async () => {
                  setOpen(false);
                  await moveClock(j.to);
                }}
              >
                <span className="clock-item-icon">{past && <Check aria-hidden="true" />}</span>
                <span>
                  <span className="t-label">{j.name}</span>
                  <span className="t-small faint clock-item-time"> · {scenarioTime(j.to)}</span>
                  {j.what && <span className="t-small muted clock-item-what">{j.what}</span>}
                </span>
              </button>
            );
          })}
          <div className="clock-menu-foot">
            <button
              type="button"
              role="menuitem"
              className="btn btn-quiet"
              onClick={async () => {
                setOpen(false);
                if (window.confirm("Reset the demo? This clears approvals, empties the mock outbox and moves the clock back to Nov 2.")) {
                  await resetDemo();
                }
              }}
            >
              <RotateCcw aria-hidden="true" /> Reset demo
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function humanJump(name: string): string {
  const words = name.replace(/_/g, " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}
