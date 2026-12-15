// Alex Reyes relationship profile (React port of app/static/js/alex.js).
// Exports:
//   useAlexData()                 shared data hook (profile + story + "what changed" diff)
//   <AlexChanges />               compact "What changed since you last looked" banner (or nothing)
//   <AlexProfile decision=... />  At a glance + Contact permissions (+ Timeline unless includeTimeline={false})
//   <AlexTimeline />              the timeline section on its own, for a separate tab
// Every number comes from the API response. Evidence kinds, never scores.
import { useEffect, useMemo, useState } from "react";
import {
  ArrowRight,
  Ban,
  CalendarClock,
  CircleCheck,
  CircleQuestionMark,
  CirclePause,
  Compass,
  ServerOff,
  ShieldCheck,
  type LucideIcon,
} from "lucide-react";
import { api } from "../api";
import type { Decision } from "../types";
import { useDashboard } from "../lib/store";
import { scenarioTime } from "../lib/format";
import {
  buildAlexView,
  diffWithStored,
  snapshotOf,
  sortEvents,
  timelineItems,
  type AlexEvent,
  type AlexProfileData,
  type DiffResult,
} from "../lib/alex";
import { Pill, SectionTitle } from "./ui";
import "./AlexProfile.css";

/* ---------- shared data hook ---------- */

export type AlexData =
  | { status: "loading" }
  | { status: "error"; detail?: string }
  | { status: "ready"; profile: AlexProfileData; events: AlexEvent[]; diff: DiffResult };

type Loaded = Exclude<AlexData, { status: "loading" }>;

// One fetch per dashboard `version`, shared by every component using the hook. The diff snapshot
// is advanced here, once per data load; diffWithStored is also idempotent per profile as_of, so a
// StrictMode double effect or a refetch at the same clock time keeps the same comparison.
let inflight: { version: number; promise: Promise<Loaded> } | null = null;

function storage(): Storage | null {
  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
}

async function fetchAlex(): Promise<Loaded> {
  const [p, s] = await Promise.all([api.alexProfile(), api.alexStory()]);
  if (!p.ok || !s.ok || !p.data?.as_of) {
    return { status: "error", detail: p.data?.error || s.data?.error || undefined };
  }
  const profile = p.data as AlexProfileData;
  const events = sortEvents((s.data?.events ?? []) as AlexEvent[]);
  const diff = diffWithStored(snapshotOf(profile, events), storage());
  return { status: "ready", profile, events, diff };
}

function loadAlex(version: number): Promise<Loaded> {
  if (inflight && inflight.version === version) return inflight.promise;
  const promise = fetchAlex().then((r) => {
    // Don't pin a failure to this version: the next mount retries.
    if (r.status === "error" && inflight?.promise === promise) inflight = null;
    return r;
  });
  inflight = { version, promise };
  return promise;
}

export function useAlexData(): AlexData {
  const { version } = useDashboard();
  const [data, setData] = useState<AlexData>({ status: "loading" });
  useEffect(() => {
    let live = true;
    loadAlex(version).then((r) => {
      if (live) setData(r);
    });
    return () => {
      live = false;
    };
  }, [version]);
  return data;
}

/* ---------- loading / error ---------- */

function AlexLoading({ label = "Loading Alex's record" }: { label?: string }) {
  return (
    <section className="section alex-loading" aria-busy="true">
      <span className="sr-only" role="status">
        {label}…
      </span>
      <div className="skeleton alex-sk alex-sk-title" />
      <div className="skeleton alex-sk" />
      <div className="skeleton alex-sk alex-sk-short" />
      <div className="skeleton alex-sk" />
    </section>
  );
}

function AlexError({ detail }: { detail?: string }) {
  return (
    <section className="section">
      <div className="callout tone-judgment alex-error" role="alert">
        <ServerOff aria-hidden="true" />
        <div>
          <p className="t-label">Can't reach the mock API, so Alex's record can't load.</p>
          <p>
            Start the mock API: <code>python mock-api/server.py</code>
          </p>
          {detail && <p className="t-small faint">{detail}</p>}
        </div>
      </div>
    </section>
  );
}

/* ---------- what changed since you last looked ---------- */

export function AlexChanges() {
  const data = useAlexData();
  if (data.status !== "ready") return null;
  const { changes, firstLook, previousAsOf } = data.diff;
  if (firstLook || !changes.length) return null;
  return (
    <section className="alex-changes" aria-labelledby="alex-changes-h">
      <div className="alex-changes-head">
        <h3 id="alex-changes-h" className="t-label">
          What changed since you last looked
        </h3>
        <p className="t-small faint">
          Since {scenarioTime(previousAsOf)} · now {scenarioTime(data.profile.as_of)}
        </p>
      </div>
      <ul className="alex-changes-list">
        {changes.map((c) => (
          <li key={c.what} className="alex-change">
            <span className="alex-change-what t-small">{c.what}</span>
            <span className="alex-change-ba">
              <span className="alex-change-before">{c.before}</span>
              <ArrowRight className="alex-change-arrow" aria-hidden="true" />
              <span className="sr-only">changed to</span>
              <span className="alex-change-after">{c.after}</span>
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

/* ---------- profile sections ---------- */

const PERMISSION_ICON: Record<string, LucideIcon> = {
  opted_in: CircleCheck,
  paused: CirclePause,
  opted_out: Ban,
  no_record: CircleQuestionMark,
};

export function AlexProfile({ decision, includeTimeline = true }: { decision: Decision; includeTimeline?: boolean }) {
  const data = useAlexData();
  const view = useMemo(
    () => (data.status === "ready" ? buildAlexView(data.profile, data.events, decision) : null),
    [data, decision],
  );

  if (data.status === "loading") return <AlexLoading />;
  if (data.status === "error" || !view) return <AlexError detail={data.status === "error" ? data.detail : undefined} />;

  return (
    <>
      <section className="section alex-section" aria-labelledby="alex-glance-h">
        <SectionTitle icon={Compass} id="alex-glance-h">
          At a glance
        </SectionTitle>
        <dl className="alex-kv">
          {view.glance.map((row) => (
            <div key={row.key} className="alex-kv-row">
              <dt>{row.key}</dt>
              <dd>
                <span className={row.muted ? "alex-kv-value muted" : "alex-kv-value"}>{row.value}</span>
                {row.sub?.map((s) => (
                  <span key={s} className="alex-kv-sub">
                    {s}
                  </span>
                ))}
              </dd>
            </div>
          ))}
        </dl>
        <p className="alex-foot t-small faint">
          As of {view.asOfWords}. This shows what Alex said and did. It never scores wealth, politics or identity.
        </p>
      </section>

      <section className="section alex-section" aria-labelledby="alex-perm-h">
        <SectionTitle icon={ShieldCheck} id="alex-perm-h">
          Contact permissions
        </SectionTitle>
        <p className="t-small faint alex-note">Read-only. Alex changes these by telling us; the system records it.</p>
        <ul className="alex-perms">
          {view.permissions.map((p) => (
            <li key={p.purpose} className="alex-perm">
              <span className="alex-perm-label">{p.label}</span>
              <span className="alex-perm-state">
                <span className={`alex-switch${p.on ? " is-on" : ""}`} aria-hidden="true">
                  <span className="alex-switch-knob" />
                </span>
                <Pill tone={p.tone} icon={PERMISSION_ICON[p.status] ?? CircleQuestionMark}>
                  {p.text}
                </Pill>
              </span>
            </li>
          ))}
        </ul>
      </section>

      {includeTimeline && <TimelineSection profile={data.profile} events={data.events} />}
    </>
  );
}

/* ---------- timeline ---------- */

function TimelineSection({ profile, events }: { profile: AlexProfileData; events: AlexEvent[] }) {
  const items = useMemo(() => timelineItems(profile, events), [profile, events]);
  return (
    <section className="section alex-section" aria-labelledby="alex-tl-h">
      <SectionTitle icon={CalendarClock} id="alex-tl-h">
        Timeline the system remembers
      </SectionTitle>
      {items.length ? (
        <ol className="alex-timeline">
          {items.map((it) => (
            <li key={it.id} className="alex-tl-item">
              <span className="alex-tl-dot" aria-hidden="true" />
              <time className="alex-tl-date" dateTime={it.at}>
                {it.date}
              </time>
              <p className="alex-tl-text">
                {it.text}
                {it.aside && <span className="alex-tl-aside"> {it.aside}</span>}
              </p>
            </li>
          ))}
        </ol>
      ) : (
        <p className="muted">Nothing recorded yet at this scenario time.</p>
      )}
    </section>
  );
}

/** The timeline on its own (for a separate "Timeline" tab). Renders a `.section` fragment like AlexProfile. */
export function AlexTimeline() {
  const data = useAlexData();
  if (data.status === "loading") return <AlexLoading label="Loading Alex's timeline" />;
  if (data.status === "error") return <AlexError detail={data.detail} />;
  return <TimelineSection profile={data.profile} events={data.events} />;
}
