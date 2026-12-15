// Alex Reyes relationship scorecard (Frontend 2).
// Everything shown here comes from the mock API, read as of the scenario clock:
//   GET /story/alex/profile  -> person + state (contact, giving, volunteer)
//   GET /story/alex          -> the story events visible so far
// Rules: evidence kinds, never scores. No wealth, political or identity profiling.
// Alex's survey mention is never linked to any survey data.
import { api } from "./api.js";
import { esc, permissionWords, PURPOSES, shortDate, scenarioTime } from "./ui.js";

const SNAPSHOT_KEY = "qwell.alex.lastSeen";

const CAPACITY_WORDS = {
  interest_in_larger_gift: "Interest in a larger gift",
};

const PERMISSION_ICON = { opted_in: "✓", paused: "⏸", opted_out: "🚫", no_record: "?" };

/** Render the scorecard for Alex into `container`. `decision` is the CONTRACT.md object for P-ALEX. */
export async function renderAlexScorecard(container, decision) {
  if (!container) return;
  container.classList.add("alex-root");
  container.innerHTML = `<div class="panel loading" role="status" aria-live="polite">Loading Alex's relationship…</div>`;

  let profileRes, storyRes;
  try {
    [profileRes, storyRes] = await Promise.all([api.alexProfile(), api.alexStory()]);
  } catch {
    profileRes = storyRes = { ok: false };
  }
  if (!profileRes?.ok || !storyRes?.ok || !profileRes.data?.state) {
    container.innerHTML = errorHTML(profileRes?.data?.error || storyRes?.data?.error);
    return;
  }

  const profile = profileRes.data;
  const events = (storyRes.data?.events || []).slice().sort((a, b) => String(a.at).localeCompare(String(b.at)));
  const snap = snapshotOf(profile, events);
  const { changes, firstLook, previousAsOf } = diffWithStored(snap);

  container.innerHTML = `
    <div class="alex-grid">
      ${scorecardHTML(profile, events, decision)}
      <div class="alex-col">
        ${permissionsHTML(profile)}
        ${changesHTML(changes, firstLook, previousAsOf, snap.as_of)}
        ${timelineHTML(profile, events)}
      </div>
    </div>
    <p class="alex-foot small muted">This card shows what Alex said and did. It never scores wealth, politics or identity.</p>`;
}

/* ---------- formatting helpers ---------- */

function money(n) {
  if (n === null || n === undefined || n === "") return "";
  const num = Number(n);
  if (!Number.isFinite(num)) return "";
  return num.toLocaleString("en-US", { style: "currency", currency: "USD", minimumFractionDigits: Number.isInteger(num) ? 0 : 2 });
}

function humanize(key) {
  const s = String(key || "").replace(/_/g, " ").trim();
  return s ? s[0].toUpperCase() + s.slice(1) : "";
}

function initials(name) {
  return String(name || "?").split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join("") || "?";
}

function giftsOf(profile) {
  const gifts = profile.state?.giving?.gifts || {};
  return Object.values(gifts).sort((a, b) => String(a.date).localeCompare(String(b.date)));
}

function isDuplicateNote(note) {
  return /listed twice|duplicate/i.test(String(note || ""));
}

function capacityWords(cap) {
  if (!cap || !cap.category) return { label: "No capacity evidence recorded", detail: "" };
  const label = CAPACITY_WORDS[cap.category] || humanize(cap.category);
  const detail = cap.stated_amount === null || cap.stated_amount === undefined
    ? "No amount stated. Never inferred."
    : `Amount they stated: ${money(cap.stated_amount)}`;
  return { label, detail };
}

function lastEvent(events, kind) {
  for (let i = events.length - 1; i >= 0; i--) if (events[i].kind === kind) return events[i];
  return null;
}

/* ---------- panel 1: scorecard ---------- */

function scorecardHTML(profile, events, decision) {
  const person = profile.person || {};
  const state = profile.state || {};
  const giving = state.giving || {};
  const vol = state.volunteer || {};
  const gifts = giftsOf(profile);
  const total = gifts.reduce((s, g) => s + (Number(g.amount_usd) || 0), 0);
  const dupes = gifts.filter((g) => isDuplicateNote(g.note));
  const cap = capacityWords(giving.capacity);

  const roles = [];
  if (gifts.length || person.ids?.donor) roles.push("Donor");
  if (vol.status || person.ids?.volunteer) roles.push(roles.length ? "volunteer" : "Volunteer");
  const subtitle = [
    roles.join(" + "),
    person.zip ? `ZIP ${person.zip}` : "",
    state.contact?.preferred_channel ? `prefers ${humanize(state.contact.preferred_channel).toLowerCase()}` : "",
  ].filter(Boolean);

  const chips = [];
  if (decision?.stage) chips.push(`<span class="chip ready"><span aria-hidden="true">●</span> Stage: ${esc(decision.stage)}</span>`);
  if (giving.capacity?.category) chips.push(`<span class="chip lav">${esc(cap.label)}</span>`);
  if (giving.capacity?.category && (giving.capacity.stated_amount === null || giving.capacity.stated_amount === undefined)) {
    chips.push(`<span class="chip peach">No stated amount</span>`);
  }

  const monthly = giving.recurring_monthly_usd
    ? `${esc(money(giving.recurring_monthly_usd))} a month${giving.platform ? ` · ${esc(giving.platform)}` : ""}`
    : "No monthly gift recorded";

  const giftsValue = gifts.length
    ? `${gifts.length} ${gifts.length === 1 ? "gift" : "gifts"} · ${esc(money(total))} total`
    : "No gifts recorded yet";

  const dupRow = dupes.length ? row("Duplicate rows caught", dupes.map((g) =>
    `<span class="alex-v-line"><span aria-hidden="true">✓</span> ${esc(shortDate(g.date))} gift (${esc(g.gift_ref)}) counted once</span>
     <span class="alex-v-sub">${esc(g.note)}</span>`).join("")) : "";

  const avail = vol.availability;
  const availChange = lastEvent(events, "availability_change");
  const volValue = avail && avail.minutes_per_week !== undefined && avail.minutes_per_week !== null
    ? `<span class="alex-v-line">About ${esc(avail.minutes_per_week)} min a week${avail.when ? `, ${esc(avail.when)}` : ""}</span>
       <span class="alex-v-sub">${availChange ? `Changed ${esc(shortDate(availChange.at))}` : "As given at signup"}${avail.reason ? ` · ${esc(avail.reason)}` : ""}</span>`
    : "No availability recorded";

  const next = decision?.next_action
    ? `<span class="alex-v-line">${esc(decision.next_action)}</span>${decision.owner ? `<span class="alex-v-sub">Owner: ${esc(decision.owner)}${decision.due_date ? ` · by ${esc(shortDate(decision.due_date))}` : ""}</span>` : ""}`
    : `<span class="muted">No decision loaded yet</span>`;

  return `
    <section class="panel alex-card" aria-labelledby="alex-name">
      <div class="alex-head">
        <div class="alex-avatar" aria-hidden="true">${esc(initials(person.name))}</div>
        <div>
          <h2 id="alex-name" class="alex-name">${esc(person.name || "Alex")}${person.pronouns ? ` <span class="muted alex-pronouns">(${esc(person.pronouns)})</span>` : ""}</h2>
          <p class="alex-sub small muted">${subtitle.map(esc).join(" · ")}</p>
        </div>
      </div>
      ${chips.length ? `<div class="alex-chips">${chips.join("")}</div>` : ""}
      <dl class="alex-kv">
        ${row("Monthly gift", monthly)}
        ${row("Gifts recorded", giftsValue)}
        ${dupRow}
        ${row("Capacity evidence", `<span class="alex-v-line">${esc(cap.label)}</span>${cap.detail ? `<span class="alex-v-sub">${esc(cap.detail)}</span>` : ""}${giving.capacity?.evidence ? `<span class="alex-v-sub">${esc(giving.capacity.evidence)}</span>` : ""}`)}
        ${row("Volunteer time", volValue)}
        ${row("Next human action", next)}
      </dl>
      <p class="small muted alex-asof">As of ${esc(scenarioTime(profile.as_of))}</p>
    </section>`;
}

function row(key, valueHTML) {
  return `<div class="alex-row"><dt>${esc(key)}</dt><dd>${valueHTML}</dd></div>`;
}

/* ---------- panel 2a: contact permissions ---------- */

function permissionsHTML(profile) {
  const prefs = profile.state?.contact?.preferences || {};
  const keys = [...Object.keys(PURPOSES), ...Object.keys(prefs).filter((k) => !(k in PURPOSES))];
  const rows = keys.map((k) => {
    const p = prefs[k] || {};
    const status = p.status || "no_record";
    const w = permissionWords(status, p.since);
    const label = PURPOSES[k] || humanize(k);
    const id = `alex-perm-${k}`;
    return `<li class="alex-perm">
      <span class="alex-perm-label" id="${esc(id)}">${esc(label)}</span>
      <span class="alex-perm-state">
        <span class="alex-switch ${w.on ? "on" : ""}" aria-hidden="true"></span>
        <span class="chip ${esc(w.css)}" id="${esc(id)}-words"><span aria-hidden="true">${PERMISSION_ICON[status] || "?"}</span> ${esc(w.text)}</span>
      </span>
    </li>`;
  }).join("");
  return `
    <section class="panel alex-section" aria-labelledby="alex-perm-h">
      <h3 id="alex-perm-h">Contact permissions</h3>
      <p class="small muted alex-note">Read-only. Alex changes these by telling us; the system records it.</p>
      <ul class="alex-perms">${rows}</ul>
    </section>`;
}

/* ---------- panel 2b: what changed ---------- */

function snapshotOf(profile, events) {
  const prefs = profile.state?.contact?.preferences || {};
  const giving = profile.state?.giving || {};
  const gifts = giftsOf(profile);
  const avail = profile.state?.volunteer?.availability || {};
  return {
    as_of: profile.as_of,
    prefs: Object.fromEntries(Object.entries(prefs).map(([k, v]) => [k, { status: v?.status || "no_record", since: v?.since || null }])),
    minutes: avail.minutes_per_week ?? null,
    when: avail.when ?? null,
    gift_count: gifts.length,
    total: gifts.reduce((s, g) => s + (Number(g.amount_usd) || 0), 0),
    capacity: giving.capacity?.category ?? null,
    capacity_amount: giving.capacity?.stated_amount ?? null,
    event_count: events.length,
  };
}

function readStored() {
  try { return JSON.parse(sessionStorage.getItem(SNAPSHOT_KEY) || "null"); } catch { return null; }
}

/** Compare with what the director last saw; keep the diff stable if re-rendered at the same clock time. */
function diffWithStored(snap) {
  const stored = readStored();
  let base = null;
  if (stored?.snap && stored.snap.as_of === snap.as_of) {
    base = stored.prev || null;
  } else if (stored?.snap) {
    base = stored.snap;
    try { sessionStorage.setItem(SNAPSHOT_KEY, JSON.stringify({ snap, prev: stored.snap })); } catch { /* storage full or blocked */ }
  } else {
    try { sessionStorage.setItem(SNAPSHOT_KEY, JSON.stringify({ snap, prev: null })); } catch { /* ignore */ }
  }
  if (!base) return { changes: [], firstLook: true, previousAsOf: null };
  return { changes: diff(base, snap), firstLook: false, previousAsOf: base.as_of };
}

function diff(a, b) {
  const out = [];
  const keys = new Set([...Object.keys(a.prefs || {}), ...Object.keys(b.prefs || {})]);
  for (const k of keys) {
    const pa = a.prefs?.[k] || { status: "no_record" };
    const pb = b.prefs?.[k] || { status: "no_record" };
    if (pa.status !== pb.status || pa.since !== pb.since) {
      out.push({ what: PURPOSES[k] || humanize(k), before: permissionWords(pa.status, pa.since).text, after: permissionWords(pb.status, pb.since).text });
    }
  }
  if (a.minutes !== b.minutes || a.when !== b.when) {
    const fmt = (m, w) => (m === null || m === undefined ? "Not recorded" : `About ${m} min a week${w ? `, ${w}` : ""}`);
    out.push({ what: "Volunteer time", before: fmt(a.minutes, a.when), after: fmt(b.minutes, b.when) });
  }
  if (a.gift_count !== b.gift_count || a.total !== b.total) {
    const fmt = (n, t) => `${n} ${n === 1 ? "gift" : "gifts"} · ${money(t)}`;
    out.push({ what: "Gifts recorded", before: fmt(a.gift_count, a.total), after: fmt(b.gift_count, b.total) });
  }
  if (a.capacity !== b.capacity || a.capacity_amount !== b.capacity_amount) {
    const fmt = (c, amt) => (c ? `${CAPACITY_WORDS[c] || humanize(c)}${amt === null || amt === undefined ? ", no amount" : `, ${money(amt)} stated`}` : "None recorded");
    out.push({ what: "Capacity evidence", before: fmt(a.capacity, a.capacity_amount), after: fmt(b.capacity, b.capacity_amount) });
  }
  if (a.event_count !== b.event_count) {
    const n = b.event_count - a.event_count;
    out.push({ what: "Timeline", before: `${a.event_count} events`, after: `${b.event_count} events${n > 0 ? ` (${n} new)` : ""}` });
  }
  return out;
}

function changesHTML(changes, firstLook, previousAsOf, asOf) {
  let body;
  if (firstLook) {
    body = `<p class="alex-note">First look at this scenario time. Move the clock and come back to see what changed.</p>`;
  } else if (!changes.length) {
    body = `<p class="alex-note">Nothing changed between ${esc(scenarioTime(previousAsOf))} and ${esc(scenarioTime(asOf))}.</p>`;
  } else {
    body = `<p class="small muted alex-note">Since ${esc(scenarioTime(previousAsOf))}:</p>
      <ul class="alex-changes">${changes.map((c) => `
        <li><span class="alex-change-what">${esc(c.what)}</span>
          <span class="alex-change-ba"><span class="alex-before">${esc(c.before)}</span>
          <span aria-hidden="true">→</span><span class="sr-only">changed to</span>
          <b>${esc(c.after)}</b></span></li>`).join("")}
      </ul>`;
  }
  return `
    <section class="panel alex-section" aria-labelledby="alex-changes-h" aria-live="polite">
      <h3 id="alex-changes-h">What changed since you last looked</h3>
      ${body}
    </section>`;
}

/* ---------- panel 2c: timeline ---------- */

function timelineHTML(profile, events) {
  const items = events.map((ev) => sentenceFor(ev, profile, events)).filter(Boolean);
  const list = items.length
    ? `<ol class="alex-timeline">${items.map((it) => `<li><b>${esc(shortDate(it.at))}</b> · ${it.html}</li>`).join("")}</ol>`
    : `<p class="alex-note">Nothing recorded yet at this scenario time.</p>`;
  return `
    <section class="panel alex-section" aria-labelledby="alex-tl-h">
      <h3 id="alex-tl-h">Timeline the system remembers</h3>
      ${list}
    </section>`;
}

function taskWhere(profile, field, at) {
  const tasks = profile.state?.volunteer?.tasks || {};
  return Object.values(tasks).find((t) => t && t[field] === at) || null;
}

function prefsChangedAt(profile, at) {
  const prefs = profile.state?.contact?.preferences || {};
  return Object.entries(prefs).filter(([, v]) => v?.since === at);
}

/** One plain sentence per event, built from its kind and the profile. Returns {at, html} or null to skip. */
function sentenceFor(ev, profile, events) {
  const at = ev.at;
  const giftRef = ev.refs?.gift_ref;
  const gift = giftRef ? profile.state?.giving?.gifts?.[giftRef] : null;
  const subj = ev.subject ? `“${esc(ev.subject)}”` : "";
  let html;

  switch (ev.kind) {
    case "receipt_sent":
      return null; // folded into the gift line
    case "signup":
      html = `Signed up to volunteer${ev.channel === "web_form" ? " on the web form" : ""}.`;
      break;
    case "gift": {
      const receipt = events.some((e) => e.kind === "receipt_sent" && e.refs?.gift_ref === giftRef);
      const amount = gift ? `${esc(money(gift.amount_usd))}${gift.recurring ? ` ${esc(gift.recurring)}` : ""} gift` : "gift";
      const first = giftsOf(profile)[0]?.gift_ref === giftRef;
      html = first ? `First ${amount} received` : `${gift ? amount : "Gift"} received`;
      if (gift?.platform) html += ` through ${esc(gift.platform)}`;
      html += ".";
      if (gift && isDuplicateNote(gift.note)) html += ` Listed twice in the export, counted once.`;
      if (receipt) html += ` <span class="muted">Platform sent the receipt.</span>`;
      break;
    }
    case "task_offered": {
      const t = taskWhere(profile, "offered_at", at);
      html = t ? `QWELL offered a first task: ${esc(t.title)}${t.estimated_minutes ? ` (about ${esc(t.estimated_minutes)} min)` : ""}.` : `QWELL offered a volunteer task.`;
      break;
    }
    case "reply": {
      const t = taskWhere(profile, "accepted_at", at);
      const parent = ev.in_reply_to ? events.find((e) => e.event_id === ev.in_reply_to) : null;
      if (t) html = `Said yes to the task: ${esc(t.title)}.`;
      else if (parent?.kind === "program_update_received") html = `Replied to the program update.`;
      else html = `Replied${parent?.subject ? ` to “${esc(parent.subject)}”` : ""}.`;
      break;
    }
    case "task_done": {
      const t = taskWhere(profile, "completed_at", at);
      html = t ? `Finished the task: ${esc(t.title)}${t.actual_minutes ? ` (took about ${esc(t.actual_minutes)} min)` : ""}.` : `Finished a volunteer task.`;
      break;
    }
    case "thank_you": {
      const t = taskWhere(profile, "thanked_at", at);
      html = t ? `QWELL thanked Alex for the task: ${esc(t.title)}.` : `QWELL said thank you.`;
      break;
    }
    case "availability_change": {
      const latest = lastEvent(events, "availability_change") === ev;
      const a = profile.state?.volunteer?.availability;
      html = latest && a?.minutes_per_week != null
        ? `Time changed to about ${esc(a.minutes_per_week)} min a week${a.reason ? ` (${esc(a.reason)})` : ""}.`
        : `Told us their availability changed.`;
      break;
    }
    case "appeal_sent":
      html = `QWELL sent a fundraising appeal${subj ? `: ${subj}` : ""}.`;
      break;
    case "giving_interest": {
      const cap = profile.state?.giving?.capacity;
      html = `Said they might give more later.${cap && cap.stated_amount == null ? " No amount stated." : ""}`;
      break;
    }
    case "preference_change": {
      const changed = prefsChangedAt(profile, at);
      if (changed.length) {
        const parts = changed.map(([k, v]) => `${v.status === "paused" ? "pause" : v.status === "opted_out" ? "stop" : v.status === "opted_in" ? "start" : "change"} ${esc((PURPOSES[k] || humanize(k)).toLowerCase())}`);
        const stillOn = Object.entries(profile.state?.contact?.preferences || {})
          .filter(([k, v]) => v?.status === "opted_in" && !changed.some(([ck]) => ck === k))
          .map(([k]) => esc((PURPOSES[k] || humanize(k)).toLowerCase()));
        html = `Asked us to ${parts.join(" and ")}.${stillOn.length ? ` ${stillOn.join(" and ").replace(/^./, (c) => c.toUpperCase())} stay on.` : ""}`;
      } else {
        html = `Changed their contact preferences.`;
      }
      break;
    }
    case "survey_mention":
      html = `Mentioned the wellbeing survey. Not linked to any survey response, by design.`;
      break;
    case "program_update_received":
      html = `Got a program update with no fundraising ask${subj ? `: ${subj}` : ""}.`;
      break;
    case "tax_summary_request":
      html = `Asked for a gift summary for their records${subj ? `: ${subj}` : ""}.`;
      break;
    default:
      html = ev.subject ? esc(ev.subject) : `${esc(humanize(ev.kind))}.`;
  }
  return { at, html };
}

/* ---------- error ---------- */

function errorHTML(detail) {
  return `<div class="panel error-box alex-error" role="alert">
    <p><span aria-hidden="true">⚠️</span> <b>Can't reach the mock API, so Alex's record can't load.</b></p>
    <p>Start the mock API: <code>python mock-api/server.py</code></p>
    ${detail ? `<p class="small muted">${esc(detail)}</p>` : ""}
  </div>`;
}
