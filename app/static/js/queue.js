// Home screen: "Who needs you today?" Briefing, four routing columns, Completed automatically feed.
import { api } from "./api.js";
import { esc, ROUTING, ROUTING_ORDER, quoteHTML, dayDate, scenarioTime, emit } from "./ui.js";

const EVENT_DAY_DEMO_TIME = "2026-12-14T10:00:00-06:00";

function latestEvidence(d) {
  return [...(d.evidence || [])].sort((a, b) => (b.at || b.date).localeCompare(a.at || a.date))[0];
}

/** Counts measured from app state (decision objects + mock outbox), never typed in. */
export function measure(decisions, outbox) {
  const by = (r) => decisions.filter((d) => d.routing === r);
  return {
    relationships: decisions.length,
    records: decisions.reduce((n, d) => n + (d.evidence?.length || 0), 0),
    ready: by("ready_for_review").filter((d) => d.approval_status !== "approved" && d.approval_status !== "held"),
    judgment: by("needs_judgment"),
    scheduled: by("scheduled_later"),
    suppressed: by("suppressed"),
    drafts: decisions.filter((d) => d.draft_eligible).length,
    approved: decisions.filter((d) => d.approval_status === "approved").length,
    held: decisions.filter((d) => d.approval_status === "held").length,
    outboxRecorded: outbox?.items?.length ?? null,
    outboxBlocked: outbox?.suppressed?.length ?? null,
  };
}

function names(list) {
  return list.map((d) => esc(d.name)).join(", ");
}

function briefingHTML(m, decisions, clock) {
  const due = decisions
    .filter((d) => d.due_date && d.routing !== "suppressed" && d.approval_status !== "approved")
    .sort((a, b) => a.due_date.localeCompare(b.due_date))[0];
  const parts = [];
  if (m.ready.length) parts.push(`<b>${m.ready.length}</b> ${m.ready.length === 1 ? "draft" : "drafts"} ready to approve (${names(m.ready)})`);
  if (m.judgment.length) parts.push(`<b>${m.judgment.length}</b> ${m.judgment.length === 1 ? "decision" : "decisions"} only you can make (${names(m.judgment)})`);
  if (m.suppressed.length) parts.push(`<b>${m.suppressed.length}</b> protected from another ask (${names(m.suppressed)})`);
  const hour = clock ? Number(String(clock.now).slice(11, 13)) : 9;
  const hello = hour < 12 ? "Good morning." : hour < 17 ? "Good afternoon." : "Good evening.";
  return `
    <section class="briefing panel" aria-labelledby="briefing-title">
      <h2 id="briefing-title" class="sr-only">Your briefing</h2>
      <p class="briefing-lead"><span aria-hidden="true">☀️</span> <b>${hello}</b> ${parts.length ? parts.join(" · ") + "." : "Nothing needs you right now."}</p>
      <ul class="briefing-list">
        <li><span aria-hidden="true">✍️</span> <b>Handled automatically:</b> ${m.relationships} relationships reviewed from ${m.records} notes and replies; ${m.drafts} drafts prepared.</li>
        <li><span aria-hidden="true">📅</span> <b>Due next:</b> ${due ? `${esc(due.next_action)} for ${esc(due.name)}, by ${esc(dayDate(due.due_date))}` : "nothing with a date yet"}.</li>
        <li><span aria-hidden="true">🛡️</span> <b>Prevented:</b> ${m.suppressed.length ? m.suppressed.map((d) => `${esc(d.name)} (${esc(d.decision_reason.split(".")[0])})`).join("; ") : "no outreach blocked"}.</li>
      </ul>
    </section>`;
}

function completedHTML(m) {
  const row = (icon, label, value, note) => `
    <li><span class="done-n">${value === null ? "—" : value}</span>
      <span><span aria-hidden="true">${icon}</span> ${label}${note ? `<span class="muted small"> · ${note}</span>` : ""}</span></li>`;
  return `
    <section class="panel completed" aria-labelledby="done-title">
      <h2 id="done-title"><span aria-hidden="true">✔️</span> Completed automatically</h2>
      <p class="muted small">Measured from what the system did at this scenario time. Nothing here is typed in.</p>
      <ul class="done-list">
        ${row("📥", "Notes and replies read", m.records)}
        ${row("🤝", "Relationships reviewed", m.relationships)}
        ${row("✍️", "Drafts prepared", m.drafts)}
        ${row("⚖️", "Decisions handed to a person", m.judgment.length)}
        ${row("🚫", "Outreach suppressed", m.suppressed.length, "no message generated")}
        ${row("📤", "Approved into the mock outbox", m.outboxRecorded, "recorded, never sent")}
        ${row("🛑", "Attempts the outbox refused", m.outboxBlocked)}
      </ul>
    </section>`;
}

function cardHTML(d) {
  const ev = latestEvidence(d);
  const evIds = (d.evidence || []).map((e) => e.source_id).join(" + ");
  const approved = d.approval_status === "approved";
  const held = d.approval_status === "held";
  const href = `#/r/${encodeURIComponent(d.relationship_id)}`;
  const meta = [];
  if (d.next_action) meta.push(`<b>Next:</b> ${esc(d.next_action)}`);
  if (d.owner) meta.push(`<b>Owner:</b> ${esc(d.owner === "Executive Director" ? "ED" : d.owner)}`);
  if (d.due_date) meta.push(`<b>By</b> ${esc(dayDate(d.due_date))}`);
  let status = "";
  let actions = "";
  switch (d.routing) {
    case "ready_for_review":
      if (approved) {
        status = `<p class="card-note ok"><span aria-hidden="true">📤</span> Approved. Recorded in the mock outbox${d.outbox?.id ? ` as ${esc(d.outbox.id)}` : ""}, <b>not sent</b>.</p>`;
        actions = `<a class="btn ghost" href="${href}">Open</a>`;
      } else {
        status = held ? `<p class="card-note"><span aria-hidden="true">⏸️</span> On hold. Nothing goes out until you approve.</p>`
          : `<span class="chip ready"><span aria-hidden="true">📝</span> Draft ready</span>`;
        actions = `<a class="btn primary" href="${href}">Review draft</a>`;
      }
      break;
    case "needs_judgment":
      status = `<p class="card-note"><b>No draft generated.</b> ${esc(d.decision_reason)}</p>`;
      actions = `<a class="btn dark" href="${href}">Decide</a>`;
      break;
    case "scheduled_later":
      status = `<p class="card-note">${esc(d.decision_reason)}</p>`;
      actions = `<a class="btn ghost" href="${href}">Open</a>`;
      break;
    case "suppressed":
      status = `<p class="card-note"><b>No message generated.</b> ${esc(d.decision_reason)}</p>`;
      actions = `<a class="btn ghost" href="${href}">Why?</a>`;
      break;
  }
  return `
    <article class="card card-${ROUTING[d.routing]?.css || "plain"}" aria-labelledby="n-${esc(d.relationship_id)}">
      <h3 class="card-name" id="n-${esc(d.relationship_id)}"><a href="${href}">${esc(d.name)}</a></h3>
      <p class="card-sub small muted">${esc(d.subtitle || d.type)}</p>
      ${quoteHTML(ev)}
      <div class="card-chips">${status.startsWith("<span") ? status : ""}<span class="chip lav">Evidence: ${esc(evIds)}</span></div>
      ${status.startsWith("<p") ? status : ""}
      ${meta.length ? `<p class="card-meta small">${meta.join(" · ")}</p>` : ""}
      <div class="card-actions">${actions}</div>
    </article>`;
}

function columnHTML(key, list) {
  const r = ROUTING[key];
  return `
    <section class="col col-${r.css}" aria-labelledby="col-${key}">
      <h2 class="col-title" id="col-${key}"><span aria-hidden="true">${r.icon}</span> ${r.label} <span class="count" aria-label="${list.length} items">${list.length}</span></h2>
      <p class="col-blurb small muted">${r.blurb}</p>
      ${list.length ? list.map(cardHTML).join("") : `<p class="col-empty small muted">Nothing here right now.</p>`}
    </section>`;
}

export async function renderQueue(main, store) {
  const payload = store.payload || {};
  const decisions = store.decisions;
  if (payload.error || payload.mock_api_reachable === false) {
    main.innerHTML = `
      <div class="panel error-box">
        <h1>Can't reach the mock API</h1>
        <p>Start it from the starter pack, then reload this page:</p>
        <p><code>python mock-api/server.py</code></p>
        ${payload.error ? `<p class="small muted">${esc(payload.error)}</p>` : ""}
      </div>`;
    return;
  }
  const outboxRes = await api.outbox();
  const m = measure(decisions, outboxRes.ok ? outboxRes.data : null);
  const head = `
    <div class="page-head">
      <h1>Who needs you today?</h1>
      <p class="muted">${store.clock ? `As of ${esc(scenarioTime(store.clock.now))} (scenario time).` : ""}
        ${payload.source === "fixture" ? `<span class="chip peach" title="Decision objects come from app/data/decisions.fixture.json until the service layer is connected">Sample decisions</span>` : ""}</p>
    </div>`;
  if (!decisions.length) {
    main.innerHTML = `${head}
      <div class="panel empty">
        <h2>Nothing has arrived yet</h2>
        <p>At ${esc(scenarioTime(store.clock?.now))} none of today's notes or replies exist yet. Move the clock to event day to see the queue.</p>
        <button class="btn primary big" type="button" id="jump-event-day">Jump to event day, 10 am</button>
      </div>`;
    main.querySelector("#jump-event-day").addEventListener("click", () => emit("move-clock", EVENT_DAY_DEMO_TIME));
    return;
  }
  const groups = Object.fromEntries(ROUTING_ORDER.map((k) => [k, decisions.filter((d) => d.routing === k)]));
  main.innerHTML = `${head}
    ${briefingHTML(m, decisions, store.clock)}
    <div class="queue">${ROUTING_ORDER.map((k) => columnHTML(k, groups[k])).join("")}</div>
    ${completedHTML(m)}`;
}
