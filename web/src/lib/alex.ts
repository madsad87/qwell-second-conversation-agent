// Alex Reyes: pure view-model logic (no React, no fetch). Ported from app/static/js/alex.js.
// Everything comes from the mock API as of the scenario clock:
//   GET /story/alex/profile -> person + state (contact, giving, volunteer)
//   GET /story/alex         -> the story events visible so far
// Rules: evidence kinds, never scores. No wealth, political or identity profiling.
// Alex's survey mention is never linked to any survey data.
import type { Decision, PermissionStatus } from "../types";
import { PURPOSES, permissionWords, scenarioTime, shortDate } from "./format";

/* ---------- API shapes (only the fields we read) ---------- */

export interface AlexGift {
  gift_ref: string;
  date: string;
  amount_usd: number;
  recurring?: string | null;
  platform?: string | null;
  receipt?: string | null;
  note?: string | null;
}

export interface AlexTask {
  title: string;
  estimated_minutes?: number | null;
  actual_minutes?: number | null;
  offered_at?: string | null;
  accepted_at?: string | null;
  completed_at?: string | null;
  thanked_at?: string | null;
  status?: string;
}

export interface AlexPreference {
  status?: PermissionStatus | string | null;
  since?: string | null;
  channel?: string | null;
}

export interface AlexProfileData {
  as_of: string;
  person?: { name?: string; pronouns?: string; zip?: string; ids?: Record<string, string> };
  state?: {
    volunteer?: {
      status?: string;
      availability?: { minutes_per_week?: number | null; when?: string | null; reason?: string | null } | null;
      tasks?: Record<string, AlexTask>;
    };
    contact?: { preferred_channel?: string | null; preferences?: Record<string, AlexPreference> };
    giving?: {
      platform?: string | null;
      recurring_monthly_usd?: number | null;
      gifts?: Record<string, AlexGift>;
      capacity?: { category?: string | null; stated_amount?: number | null; evidence?: string | null } | null;
    };
  } | null;
}

export interface AlexEvent {
  event_id: string;
  at: string;
  kind: string;
  channel?: string | null;
  subject?: string | null;
  in_reply_to?: string | null;
  refs?: Record<string, string | undefined> | null;
}

/* ---------- small helpers ---------- */

const CAPACITY_WORDS: Record<string, string> = {
  interest_in_larger_gift: "Interest in a larger gift",
};

export function money(n: unknown): string {
  if (n === null || n === undefined || n === "") return "";
  const num = Number(n);
  if (!Number.isFinite(num)) return "";
  return num.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: Number.isInteger(num) ? 0 : 2,
  });
}

export function humanize(key: string | null | undefined): string {
  const s = String(key || "").replace(/_/g, " ").trim();
  return s ? s[0].toUpperCase() + s.slice(1) : "";
}

function purposeLabel(key: string): string {
  return (PURPOSES as Record<string, string>)[key] || humanize(key);
}

/** Only a gift note that says so counts as a caught duplicate row. */
export function isListedTwice(note: string | null | undefined): boolean {
  return /listed twice/i.test(String(note || ""));
}

export function giftsOf(profile: AlexProfileData): AlexGift[] {
  const gifts = profile.state?.giving?.gifts || {};
  return Object.values(gifts).sort((a, b) => String(a.date).localeCompare(String(b.date)));
}

export function sortEvents(events: AlexEvent[] | null | undefined): AlexEvent[] {
  return (events || []).slice().sort((a, b) => String(a.at).localeCompare(String(b.at)));
}

function lastEvent(events: AlexEvent[], kind: string): AlexEvent | null {
  for (let i = events.length - 1; i >= 0; i--) if (events[i].kind === kind) return events[i];
  return null;
}

function capacityLabel(category: string | null | undefined): string {
  return category ? CAPACITY_WORDS[category] || humanize(category) : "";
}

function minutesWords(m: number | null | undefined, when?: string | null): string {
  return m === null || m === undefined ? "Not recorded" : `About ${m} min a week${when ? `, ${when}` : ""}`;
}

/* ---------- view model ---------- */

export interface KV {
  key: string;
  value: string;
  /** Quieter supporting lines under the value (14px meta). */
  sub?: string[];
  muted?: boolean;
}

export interface PermissionRow {
  purpose: string;
  label: string;
  status: string;
  text: string;
  tone: string;
  on: boolean;
}

export interface TimelineItem {
  id: string;
  at: string;
  date: string;
  text: string;
  /** Optional quiet aside after the sentence, e.g. "Platform sent the receipt." */
  aside?: string;
}

export interface AlexView {
  asOf: string;
  asOfWords: string;
  glance: KV[];
  permissions: PermissionRow[];
  timeline: TimelineItem[];
}

export function buildAlexView(
  profile: AlexProfileData,
  rawEvents: AlexEvent[],
  decision?: Pick<Decision, "next_action" | "owner" | "due_date"> | null,
): AlexView {
  const events = sortEvents(rawEvents);
  return {
    asOf: profile.as_of,
    asOfWords: scenarioTime(profile.as_of),
    glance: glanceRows(profile, events, decision),
    permissions: permissionRows(profile),
    timeline: timelineItems(profile, events),
  };
}

export function glanceRows(
  profile: AlexProfileData,
  events: AlexEvent[],
  decision?: Pick<Decision, "next_action" | "owner" | "due_date"> | null,
): KV[] {
  const giving = profile.state?.giving || {};
  const vol = profile.state?.volunteer || {};
  const gifts = giftsOf(profile);
  const total = gifts.reduce((s, g) => s + (Number(g.amount_usd) || 0), 0);
  const rows: KV[] = [];

  rows.push(
    giving.recurring_monthly_usd
      ? {
          key: "Monthly gift",
          value: `${money(giving.recurring_monthly_usd)} a month`,
          sub: giving.platform ? [giving.platform] : undefined,
        }
      : { key: "Monthly gift", value: "No monthly gift recorded", muted: true },
  );

  rows.push(
    gifts.length
      ? { key: "Gifts recorded", value: `${gifts.length} ${gifts.length === 1 ? "gift" : "gifts"} · ${money(total)} total` }
      : { key: "Gifts recorded", value: "No gifts recorded yet", muted: true },
  );

  const dupes = gifts.filter((g) => isListedTwice(g.note));
  if (dupes.length) {
    rows.push({
      key: "Duplicate rows caught",
      value: dupes.length === 1 ? "1 gift listed twice, counted once" : `${dupes.length} gifts listed twice, each counted once`,
      sub: dupes.map((g) => `${shortDate(g.date)} gift ${g.gift_ref}: ${g.note}`),
    });
  }

  const cap = giving.capacity;
  if (cap?.category) {
    const sub: string[] = [
      cap.stated_amount === null || cap.stated_amount === undefined
        ? "No amount stated. Never inferred."
        : `Amount they stated: ${money(cap.stated_amount)}`,
    ];
    if (cap.evidence) sub.push(cap.evidence);
    rows.push({ key: "Capacity evidence", value: capacityLabel(cap.category), sub });
  } else {
    rows.push({ key: "Capacity evidence", value: "None recorded", sub: ["No amount stated. Never inferred."], muted: true });
  }

  const avail = vol.availability;
  if (avail && avail.minutes_per_week !== undefined && avail.minutes_per_week !== null) {
    const change = lastEvent(events, "availability_change");
    rows.push({
      key: "Volunteer time",
      value: minutesWords(avail.minutes_per_week, avail.when),
      sub: [`${change ? `Changed ${shortDate(change.at)}` : "As given at signup"}${avail.reason ? ` · ${avail.reason}` : ""}`],
    });
  } else {
    rows.push({ key: "Volunteer time", value: "No availability recorded", muted: true });
  }

  if (decision?.next_action) {
    const meta = [decision.owner ? `Owner: ${decision.owner}` : "", decision.due_date ? `by ${shortDate(decision.due_date)}` : ""]
      .filter(Boolean)
      .join(" · ");
    rows.push({ key: "Next human action", value: decision.next_action, sub: meta ? [meta] : undefined });
  } else {
    rows.push({ key: "Next human action", value: "No decision loaded yet", muted: true });
  }
  return rows;
}

export function permissionRows(profile: AlexProfileData): PermissionRow[] {
  const prefs = profile.state?.contact?.preferences || {};
  const keys = [...Object.keys(PURPOSES), ...Object.keys(prefs).filter((k) => !(k in PURPOSES))];
  return keys.map((k) => {
    const p = prefs[k] || {};
    const status = p.status || "no_record";
    const w = permissionWords(status, p.since);
    return { purpose: k, label: purposeLabel(k), status, text: w.text, tone: w.tone, on: w.on };
  });
}

/* ---------- timeline sentences ---------- */

function taskWhere(profile: AlexProfileData, field: keyof AlexTask, at: string): AlexTask | null {
  const tasks = profile.state?.volunteer?.tasks || {};
  return Object.values(tasks).find((t) => t && t[field] === at) || null;
}

function verbFor(status: string | null | undefined): string {
  if (status === "paused") return "pause";
  if (status === "opted_out") return "stop";
  if (status === "opted_in") return "start";
  return "change";
}

/** One plain sentence per event. Returns null for events folded into another line (receipts). */
export function sentenceFor(
  ev: AlexEvent,
  profile: AlexProfileData,
  events: AlexEvent[],
): { text: string; aside?: string } | null {
  const at = ev.at;
  const subj = ev.subject ? `“${ev.subject}”` : "";

  switch (ev.kind) {
    case "receipt_sent":
      return null;
    case "signup":
      return { text: `Signed up to volunteer${ev.channel === "web_form" ? " on the web form" : ""}.` };
    case "gift": {
      const giftRef = ev.refs?.gift_ref;
      const gift = giftRef ? profile.state?.giving?.gifts?.[giftRef] : undefined;
      const receipt = events.some((e) => e.kind === "receipt_sent" && e.refs?.gift_ref === giftRef);
      const amount = gift ? `${money(gift.amount_usd)}${gift.recurring ? ` ${gift.recurring}` : ""} gift` : "gift";
      const first = !!giftRef && giftsOf(profile)[0]?.gift_ref === giftRef;
      let text = first ? `First ${amount} received` : gift ? `${amount[0].toUpperCase()}${amount.slice(1)} received` : "Gift received";
      if (gift?.platform) text += ` through ${gift.platform}`;
      text += ".";
      if (gift && isListedTwice(gift.note)) text += " Listed twice in the export, counted once.";
      return receipt ? { text, aside: "Platform sent the receipt." } : { text };
    }
    case "task_offered": {
      const t = taskWhere(profile, "offered_at", at);
      return {
        text: t
          ? `QWELL offered a first task: ${t.title}${t.estimated_minutes ? ` (about ${t.estimated_minutes} min)` : ""}.`
          : "QWELL offered a volunteer task.",
      };
    }
    case "reply": {
      const t = taskWhere(profile, "accepted_at", at);
      const parent = ev.in_reply_to ? events.find((e) => e.event_id === ev.in_reply_to) : undefined;
      if (t) return { text: `Said yes to the task: ${t.title}.` };
      if (parent?.kind === "program_update_received") return { text: "Replied to the program update." };
      return { text: `Replied${parent?.subject ? ` to “${parent.subject}”` : ""}.` };
    }
    case "task_done": {
      const t = taskWhere(profile, "completed_at", at);
      return {
        text: t
          ? `Finished the task: ${t.title}${t.actual_minutes ? ` (took about ${t.actual_minutes} min)` : ""}.`
          : "Finished a volunteer task.",
      };
    }
    case "thank_you": {
      const t = taskWhere(profile, "thanked_at", at);
      return { text: t ? `QWELL thanked Alex for the task: ${t.title}.` : "QWELL said thank you." };
    }
    case "availability_change": {
      const latest = lastEvent(events, "availability_change") === ev;
      const a = profile.state?.volunteer?.availability;
      return {
        text:
          latest && a?.minutes_per_week != null
            ? `Time changed to about ${a.minutes_per_week} min a week${a.reason ? ` (${a.reason})` : ""}.`
            : "Told us their availability changed.",
      };
    }
    case "appeal_sent":
      return { text: `QWELL sent a fundraising appeal${subj ? `: ${subj}` : ""}.` };
    case "giving_interest": {
      const cap = profile.state?.giving?.capacity;
      return { text: `Said they might give more later.${cap && cap.stated_amount == null ? " No amount stated." : ""}` };
    }
    case "preference_change": {
      const prefs = profile.state?.contact?.preferences || {};
      const changed = Object.entries(prefs).filter(([, v]) => v?.since === at);
      if (!changed.length) return { text: "Changed their contact preferences." };
      const parts = changed.map(([k, v]) => `${verbFor(v.status)} ${purposeLabel(k).toLowerCase()}`);
      const stillOn = Object.entries(prefs)
        .filter(([k, v]) => v?.status === "opted_in" && !changed.some(([ck]) => ck === k))
        .map(([k]) => purposeLabel(k).toLowerCase());
      const tail = stillOn.length ? ` ${stillOn.join(" and ").replace(/^./, (c) => c.toUpperCase())} stay on.` : "";
      return { text: `Asked us to ${parts.join(" and ")}.${tail}` };
    }
    case "survey_mention":
      // Never linked to any survey data, by design.
      return { text: "Mentioned the wellbeing survey. Not linked to any survey response, by design." };
    case "program_update_received":
      return { text: `Got a program update with no fundraising ask${subj ? `: ${subj}` : ""}.` };
    case "tax_summary_request":
      return { text: `Asked for a gift summary for their records${subj ? `: ${subj}` : ""}.` };
    default:
      return { text: ev.subject ? ev.subject : `${humanize(ev.kind)}.` };
  }
}

export function timelineItems(profile: AlexProfileData, rawEvents: AlexEvent[]): TimelineItem[] {
  const events = sortEvents(rawEvents);
  const out: TimelineItem[] = [];
  for (const ev of events) {
    const s = sentenceFor(ev, profile, events);
    if (s) out.push({ id: ev.event_id, at: ev.at, date: shortDate(ev.at), ...s });
  }
  return out;
}

/* ---------- "what changed since you last looked" ---------- */

export const SNAPSHOT_KEY = "qwell.alex.lastSeen";

export interface AlexSnapshot {
  as_of: string;
  prefs: Record<string, { status: string; since: string | null }>;
  minutes: number | null;
  when: string | null;
  gift_count: number;
  total: number;
  capacity: string | null;
  capacity_amount: number | null;
  event_count: number;
}

export interface StoredSnapshots {
  snap: AlexSnapshot;
  prev: AlexSnapshot | null;
}

export interface ChangeRow {
  what: string;
  before: string;
  after: string;
}

export interface DiffResult {
  changes: ChangeRow[];
  firstLook: boolean;
  previousAsOf: string | null;
}

export function snapshotOf(profile: AlexProfileData, events: AlexEvent[]): AlexSnapshot {
  const prefs = profile.state?.contact?.preferences || {};
  const giving = profile.state?.giving || {};
  const gifts = giftsOf(profile);
  const avail = profile.state?.volunteer?.availability || {};
  return {
    as_of: profile.as_of,
    prefs: Object.fromEntries(
      Object.entries(prefs).map(([k, v]) => [k, { status: v?.status || "no_record", since: v?.since || null }]),
    ),
    minutes: avail.minutes_per_week ?? null,
    when: avail.when ?? null,
    gift_count: gifts.length,
    total: gifts.reduce((s, g) => s + (Number(g.amount_usd) || 0), 0),
    capacity: giving.capacity?.category ?? null,
    capacity_amount: giving.capacity?.stated_amount ?? null,
    event_count: (events || []).length,
  };
}

export function diffSnapshots(a: AlexSnapshot, b: AlexSnapshot): ChangeRow[] {
  const out: ChangeRow[] = [];
  const keys = new Set([...Object.keys(a.prefs || {}), ...Object.keys(b.prefs || {})]);
  for (const k of keys) {
    const pa = a.prefs?.[k] || { status: "no_record", since: null };
    const pb = b.prefs?.[k] || { status: "no_record", since: null };
    if (pa.status !== pb.status || pa.since !== pb.since) {
      out.push({
        what: purposeLabel(k),
        before: permissionWords(pa.status, pa.since).text,
        after: permissionWords(pb.status, pb.since).text,
      });
    }
  }
  if (a.minutes !== b.minutes || a.when !== b.when) {
    out.push({ what: "Volunteer time", before: minutesWords(a.minutes, a.when), after: minutesWords(b.minutes, b.when) });
  }
  if (a.gift_count !== b.gift_count || a.total !== b.total) {
    const fmt = (n: number, t: number) => `${n} ${n === 1 ? "gift" : "gifts"} · ${money(t)}`;
    out.push({ what: "Gifts recorded", before: fmt(a.gift_count, a.total), after: fmt(b.gift_count, b.total) });
  }
  if (a.capacity !== b.capacity || a.capacity_amount !== b.capacity_amount) {
    const fmt = (c: string | null, amt: number | null) =>
      c ? `${capacityLabel(c)}${amt === null || amt === undefined ? ", no amount" : `, ${money(amt)} stated`}` : "None recorded";
    out.push({ what: "Capacity evidence", before: fmt(a.capacity, a.capacity_amount), after: fmt(b.capacity, b.capacity_amount) });
  }
  if (a.event_count !== b.event_count) {
    const n = b.event_count - a.event_count;
    out.push({
      what: "Timeline",
      before: `${a.event_count} events`,
      after: `${b.event_count} events${n > 0 ? ` (${n} new)` : ""}`,
    });
  }
  return out;
}

/**
 * Pure step: given what was stored and a fresh snapshot, return the diff and what to store next.
 * Idempotent per as_of: re-running with the same snapshot time keeps comparing against the same
 * previous snapshot (so React StrictMode double effects and refetches at one clock time are stable).
 */
export function advanceSnapshots(
  stored: StoredSnapshots | null,
  snap: AlexSnapshot,
): { result: DiffResult; next: StoredSnapshots } {
  let base: AlexSnapshot | null;
  let next: StoredSnapshots;
  if (stored?.snap && stored.snap.as_of === snap.as_of) {
    base = stored.prev || null;
    next = { snap, prev: stored.prev || null };
  } else if (stored?.snap) {
    base = stored.snap;
    next = { snap, prev: stored.snap };
  } else {
    base = null;
    next = { snap, prev: null };
  }
  const result: DiffResult = base
    ? { changes: diffSnapshots(base, snap), firstLook: false, previousAsOf: base.as_of }
    : { changes: [], firstLook: true, previousAsOf: null };
  return { result, next };
}

type MinimalStorage = Pick<Storage, "getItem" | "setItem">;

/** Read, diff and persist in one step. Safe to call repeatedly for the same as_of. */
export function diffWithStored(snap: AlexSnapshot, storage: MinimalStorage | null | undefined): DiffResult {
  let stored: StoredSnapshots | null = null;
  try {
    stored = JSON.parse(storage?.getItem(SNAPSHOT_KEY) || "null");
  } catch {
    stored = null;
  }
  const { result, next } = advanceSnapshots(stored, snap);
  try {
    storage?.setItem(SNAPSHOT_KEY, JSON.stringify(next));
  } catch {
    /* storage full or blocked */
  }
  return result;
}
