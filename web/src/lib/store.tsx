// Shared dashboard state: decision objects, scenario clock, outbox listing, selection, toasts.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { api } from "../api";
import type { Clock, Decision, DecisionsPayload, OutboxListing } from "../types";
import { scenarioTime } from "./format";

/** The demo's event-day moment: just after Juniper's 9:40 am reply (PN14) arrives. */
export const EVENT_DAY_DEMO_TIME = "2026-12-14T10:00:00-06:00";

interface DashboardState {
  loading: boolean;
  payload: DecisionsPayload | null;
  decisions: Decision[];
  clock: Clock | null;
  outbox: OutboxListing | null;
  /** Bumps every time the data reloads; components that fetch their own data can depend on it. */
  version: number;
  selectedId: string | null;
  select: (id: string | null) => void;
  find: (id: string) => Decision | undefined;
  refresh: () => Promise<void>;
  moveClock: (to: string) => Promise<void>;
  resetDemo: () => Promise<void>;
  toast: (message: string) => void;
  toastMessage: string | null;
}

const Ctx = createContext<DashboardState | null>(null);

function readHash(): string | null {
  const m = window.location.hash.match(/^#\/r\/([\w-]+)/);
  return m ? decodeURIComponent(m[1]) : null;
}

export function DashboardProvider({ children }: { children: ReactNode }) {
  const [loading, setLoading] = useState(true);
  const [payload, setPayload] = useState<DecisionsPayload | null>(null);
  const [clock, setClock] = useState<Clock | null>(null);
  const [outbox, setOutbox] = useState<OutboxListing | null>(null);
  const [version, setVersion] = useState(0);
  const [selectedId, setSelectedId] = useState<string | null>(readHash());
  const [toastMessage, setToastMessage] = useState<string | null>(null);
  const toastTimer = useRef<number | undefined>(undefined);

  const toast = useCallback((message: string) => {
    setToastMessage(message);
    window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToastMessage(null), 4000);
  }, []);

  const refresh = useCallback(async () => {
    const [d, c, o] = await Promise.all([api.decisions(), api.clock(), api.outbox()]);
    setPayload(d.ok ? d.data : { decisions: [], error: d.data?.error || d.data?.message || `HTTP ${d.status}` });
    setClock(c.ok ? c.data : null);
    setOutbox(o.ok ? o.data : null);
    setVersion((v) => v + 1);
    setLoading(false);
  }, []);

  const moveClock = useCallback(
    async (to: string) => {
      const r = await api.advanceClock(to);
      if (r.ok) {
        const n = r.data.story_events_now_visible?.length ?? 0;
        toast(`Clock moved to ${scenarioTime(r.data.now)}${n ? ` · ${n} new story event${n === 1 ? "" : "s"}` : ""}`);
      } else {
        toast(`The clock didn't move: ${r.data?.error ?? "the mock API refused"}`);
      }
      await refresh();
    },
    [refresh, toast],
  );

  const resetDemo = useCallback(async () => {
    const r = await api.resetDemo();
    toast(r.ok ? "Demo reset. The clock is back at Nov 2." : "Reset failed. Is the mock API running?");
    sessionStorage.clear();
    setSelectedId(null);
    await refresh();
  }, [refresh, toast]);

  const select = useCallback((id: string | null) => {
    setSelectedId(id);
    const hash = id ? `#/r/${encodeURIComponent(id)}` : "#/";
    if (window.location.hash !== hash) window.history.pushState(null, "", hash);
  }, []);

  useEffect(() => {
    refresh();
    const onPop = () => setSelectedId(readHash());
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, [refresh]);

  const value = useMemo<DashboardState>(() => {
    const decisions = payload?.decisions ?? [];
    return {
      loading,
      payload,
      decisions,
      clock,
      outbox,
      version,
      selectedId,
      select,
      find: (id) => decisions.find((d) => d.relationship_id === id),
      refresh,
      moveClock,
      resetDemo,
      toast,
      toastMessage,
    };
  }, [loading, payload, clock, outbox, version, selectedId, select, refresh, moveClock, resetDemo, toast, toastMessage]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useDashboard(): DashboardState {
  const v = useContext(Ctx);
  if (!v) throw new Error("useDashboard must be used inside <DashboardProvider>");
  return v;
}
