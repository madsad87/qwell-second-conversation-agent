// Plain-language vocabulary and date formatting shared by every view.
import type { PermissionStatus, Purpose, Routing } from "../types";

export const ROUTING: Record<Routing, { label: string; short: string; tone: string; blurb: string }> = {
  ready_for_review: {
    label: "Ready for review",
    short: "Ready",
    tone: "ready",
    blurb: "A draft is waiting. You approve, edit or hold it.",
  },
  needs_judgment: {
    label: "Needs your judgment",
    short: "Your call",
    tone: "judgment",
    blurb: "Terms, money, privacy or anything unsure. No draft generated.",
  },
  scheduled_later: {
    label: "Scheduled for later",
    short: "Later",
    tone: "scheduled",
    blurb: "Not now, and not a no. It comes back on its date.",
  },
  suppressed: {
    label: "Suppressed",
    short: "Protected",
    tone: "suppressed",
    blurb: "Opted out or do-not-contact. No message generated.",
  },
};

export const ROUTING_ORDER: Routing[] = ["ready_for_review", "needs_judgment", "scheduled_later", "suppressed"];

export const PURPOSES: Record<Purpose, string> = {
  fundraising_appeals: "Fundraising appeals",
  program_updates: "Program updates",
  volunteer_asks: "Volunteer asks",
  event_invites: "Event invites",
};

export const PURPOSE_WORDS: Record<string, string> = { ...PURPOSES, direct_reply: "Direct reply to their message" };

export const STAGE_WORDS: Record<string, string> = {
  introduced: "Introduced",
  curious: "Curious",
  terms: "Talking terms",
  partner: "Partner",
  stewarding: "Stewarding",
  lapsed: "Lapsed",
  suppressed: "Do not contact",
};

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

function parts(value: string) {
  const [y, m, d] = value.slice(0, 10).split("-").map(Number);
  return { y, m, d, dow: new Date(Date.UTC(y, m - 1, d)).getUTCDay() };
}

/** "Dec 14". The date part is read literally (scenario times carry their own offset). */
export function shortDate(value?: string | null): string {
  if (!value) return "";
  const { m, d } = parts(value);
  return `${MONTHS[m - 1]} ${d}`;
}

/** "Fri Dec 18" */
export function dayDate(value?: string | null): string {
  if (!value) return "";
  const { m, d, dow } = parts(value);
  return `${DAYS[dow]} ${MONTHS[m - 1]} ${d}`;
}

/** "Mon Dec 14, 10:00 am" */
export function scenarioTime(iso?: string | null): string {
  if (!iso) return "";
  const [hh, mm] = iso.slice(11, 16).split(":").map(Number);
  const h = hh % 12 || 12;
  return `${dayDate(iso)}, ${h}:${String(mm).padStart(2, "0")} ${hh >= 12 ? "pm" : "am"}`;
}

/** Whole days from `from` to `to` (dates only). */
export function daysBetween(from: string, to: string): number {
  const a = parts(from);
  const b = parts(to);
  return Math.round((Date.UTC(b.y, b.m - 1, b.d) - Date.UTC(a.y, a.m - 1, a.d)) / 86_400_000);
}

/** "Due in 4 days", "Due today", "Overdue by 2 days" relative to the scenario clock. */
export function dueWords(due: string | null, now?: string | null): string | null {
  if (!due) return null;
  if (!now) return `Due ${dayDate(due)}`;
  const n = daysBetween(now, due);
  if (n === 0) return "Due today";
  if (n === 1) return "Due tomorrow";
  if (n > 1 && n <= 14) return `Due in ${n} days`;
  if (n < 0) return `Overdue by ${-n} day${n === -1 ? "" : "s"}`;
  return `Back ${dayDate(due)}`;
}

export function permissionWords(status?: PermissionStatus | string | null, since?: string | null) {
  const when = since ? ` ${shortDate(since)}` : "";
  switch (status) {
    case "opted_in":
      return { text: since ? `On since${when}` : "On", tone: "ready", on: true };
    case "paused":
      return { text: `Paused${when}`, tone: "suppressed", on: false };
    case "opted_out":
      return { text: `Opted out${when}`, tone: "suppressed", on: false };
    default:
      return { text: "No record — ask first", tone: "judgment", on: false };
  }
}

export function initials(name: string): string {
  return name
    .replace(/[^A-Za-z& ]/g, "")
    .split(/\s+/)
    .filter((w) => w && w !== "&")
    .slice(0, 2)
    .map((w) => w[0].toUpperCase())
    .join("");
}

const TINTS = ["lavender", "rose", "blush", "peach"] as const;
/** Stable tile tint per relationship. */
export function tint(id: string): (typeof TINTS)[number] {
  let h = 0;
  for (const c of id) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return TINTS[h % TINTS.length];
}

export function greeting(now?: string | null): string {
  const hour = now ? Number(now.slice(11, 13)) : 9;
  return hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
}
