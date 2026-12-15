// Shared helpers and the plain-language vocabulary every view uses.

/** Escape text for safe insertion into HTML templates. */
export function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

/** The four routing states (CONTRACT.md). Status is always icon + words, never color alone. */
export const ROUTING = {
  ready_for_review: { icon: "✅", label: "Ready for review", css: "ready", blurb: "A draft is waiting. You approve, edit or hold it." },
  needs_judgment: { icon: "⚖️", label: "Needs your judgment", css: "judgment", blurb: "Terms, money, privacy or anything unsure. No draft generated." },
  scheduled_later: { icon: "🗓️", label: "Scheduled for later", css: "scheduled", blurb: "Not now, and not a no. We'll bring it back on the date." },
  suppressed: { icon: "🚫", label: "Suppressed", css: "suppressed", blurb: "Opted out or do-not-contact. No message generated." },
};
export const ROUTING_ORDER = ["ready_for_review", "needs_judgment", "scheduled_later", "suppressed"];

export const PURPOSES = {
  fundraising_appeals: "Fundraising appeals",
  program_updates: "Program updates",
  volunteer_asks: "Volunteer asks",
  event_invites: "Event invites",
};

/** Words for a permission status. `since` is an ISO time or date, optional. */
export function permissionWords(status, since) {
  const when = since ? ` ${shortDate(since)}` : "";
  switch (status) {
    case "opted_in": return { text: `On${since ? ` since${when}` : ""}`, css: "ready", on: true };
    case "paused": return { text: `Paused${when}`, css: "suppressed", on: false };
    case "opted_out": return { text: `Opted out${when}`, css: "suppressed", on: false };
    case "no_record":
    default: return { text: "No record — ask first", css: "judgment", on: false };
  }
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

/** "Dec 14" from "2026-12-14" or an ISO time (date part read literally, no timezone shift). */
export function shortDate(value) {
  if (!value) return "";
  const [y, m, d] = String(value).slice(0, 10).split("-").map(Number);
  return `${MONTHS[m - 1]} ${d}`;
}

/** "Fri Dec 18" */
export function dayDate(value) {
  if (!value) return "";
  const [y, m, d] = String(value).slice(0, 10).split("-").map(Number);
  const dow = new Date(Date.UTC(y, m - 1, d)).getUTCDay();
  return `${DAYS[dow]} ${MONTHS[m - 1]} ${d}`;
}

/** "Mon Dec 14, 10:00 am" from a scenario ISO time, read in its own offset. */
export function scenarioTime(iso) {
  if (!iso) return "";
  const time = String(iso).slice(11, 16);
  let [h, min] = time.split(":").map(Number);
  const ampm = h >= 12 ? "pm" : "am";
  h = h % 12 || 12;
  return `${dayDate(iso)}, ${h}:${String(min).padStart(2, "0")} ${ampm}`;
}

/** Evidence quote block: exact words, source id, date, who said it. */
export function quoteHTML(ev) {
  if (!ev) return "";
  const who = ev.from_role ? `${esc(ev.from_role)} · ` : "";
  return `<blockquote class="quote"><q>${esc(ev.quote)}</q>
    <span class="cite">${who}${esc(shortDate(ev.date || ev.at))} · source ${esc(ev.source_id)}</span></blockquote>`;
}

export function routingChip(routing) {
  const r = ROUTING[routing];
  return r ? `<span class="chip ${r.css}"><span aria-hidden="true">${r.icon}</span> ${esc(r.label)}</span>` : "";
}

let toastTimer;
export function toast(message) {
  const el = document.getElementById("toast");
  el.textContent = message;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 4000);
}

/** Tiny event bus so views can refresh when the clock or a decision changes. */
const listeners = {};
export function on(name, fn) { (listeners[name] ||= []).push(fn); }
export function emit(name, detail) { (listeners[name] || []).forEach((fn) => fn(detail)); }
