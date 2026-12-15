// Relationship detail: evidence, permissions, history, and the draft edit / approve / hold flow.
import { api } from "./api.js";
import { esc, ROUTING, PURPOSES, routingChip, quoteHTML, permissionWords, dayDate, shortDate, emit, toast } from "./ui.js";
import { renderAlexScorecard } from "./alex.js";

const PURPOSE_WORDS = { ...PURPOSES, direct_reply: "Direct reply to their message" };
const STAGE_WORDS = {
  introduced: "Introduced", curious: "Curious", terms: "Talking terms", partner: "Partner",
  stewarding: "Stewarding", lapsed: "Lapsed", suppressed: "Do not contact",
};
const EVENT_WORDS = { routed: "Sorted", drafted: "Draft prepared", approved: "Approved", held: "Put on hold", suppressed: "Suppressed" };

function evidenceHTML(d) {
  const items = [...(d.evidence || [])].sort((a, b) => (b.at || b.date).localeCompare(a.at || a.date));
  return `
    <section class="panel" aria-labelledby="ev-title">
      <h2 id="ev-title"><span aria-hidden="true">🔎</span> Evidence</h2>
      <p class="small muted">Exact words, with who said them, when, and the source record.</p>
      ${items.map((e) => `${quoteHTML(e)}${e.public_source ? `
        <p class="small"><button class="btn link" type="button" data-source="${esc(e.public_source)}">Public source ${esc(e.public_source)}</button>
        <span class="source-detail" data-for="${esc(e.public_source)}"></span></p>` : ""}`).join("")}
    </section>`;
}

function factsHTML(d) {
  const rows = [
    ["Stage", STAGE_WORDS[d.stage] || d.stage],
    ["Next action", d.next_action || "None. Nothing will be sent."],
    ["Owner", d.owner || "—"],
    ["Due", d.due_date ? dayDate(d.due_date) : "No date"],
  ];
  return `
    <section class="panel" aria-labelledby="facts-title">
      <h2 id="facts-title"><span aria-hidden="true">📌</span> What happens next</h2>
      <dl class="kv">${rows.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>
    </section>`;
}

function permissionsHTML(d) {
  const perms = d.contact_permissions || {};
  return `
    <section class="panel" aria-labelledby="perm-title">
      <h2 id="perm-title"><span aria-hidden="true">🔐</span> Contact permissions</h2>
      <p class="small muted">Per purpose. A pause or opt-out for one purpose leaves the others alone.</p>
      <ul class="perm-list">
        ${Object.entries(PURPOSES).map(([key, label]) => {
          const w = permissionWords(perms[key]);
          return `<li><span>${esc(label)}</span><span class="chip ${w.css}">${esc(w.text)}</span></li>`;
        }).join("")}
      </ul>
    </section>`;
}

function historyHTML(d) {
  const items = d.audit_history || [];
  if (!items.length) return "";
  return `
    <section class="panel" aria-labelledby="hist-title">
      <h2 id="hist-title"><span aria-hidden="true">🧾</span> What the system did</h2>
      <ol class="history">
        ${items.map((h) => `<li><b>${esc(shortDate(h.at))}</b> · ${esc(EVENT_WORDS[h.event] || h.event)}
          by ${h.by === "person" ? "you" : "the system"}${h.detail ? `: ${esc(h.detail)}` : ""}</li>`).join("")}
      </ol>
    </section>`;
}

function draftHTML(d) {
  if (d.routing !== "ready_for_review" || !d.draft_eligible) {
    const r = ROUTING[d.routing];
    const why = d.routing === "suppressed"
      ? "Nothing will be drafted or sent to them. The opt-out is honored for every purpose."
      : d.routing === "scheduled_later"
        ? `It comes back${d.due_date ? ` on ${esc(dayDate(d.due_date))}` : " later"}. This is not an opt-out.`
        : "This is a decision for a person. Read their exact words above, then reply yourself or tell the agent lead your answer.";
    return `
      <section class="panel no-draft" aria-labelledby="draft-title">
        <h2 id="draft-title"><span aria-hidden="true">${r?.icon || ""}</span> No draft generated</h2>
        <p>${esc(d.decision_reason)}</p>
        <p class="muted">${why}</p>
        ${d.routing === "needs_judgment" && d.approval_status !== "held"
          ? `<button class="btn ghost" type="button" id="hold-btn">Hold for later</button>` : ""}
        ${d.approval_status === "held" ? `<p class="chip">On hold</p>` : ""}
      </section>`;
  }
  const o = d.outreach || {};
  const approved = d.approval_status === "approved";
  return `
    <section class="panel draft" aria-labelledby="draft-title">
      <h2 id="draft-title"><span aria-hidden="true">✉️</span> ${approved ? "Approved message" : "Draft for your review"}</h2>
      <p class="small muted">To ${esc(o.to)} · ${esc(o.channel || "email")} · ${esc(PURPOSE_WORDS[o.purpose] || o.purpose)}
        ${o.related_id ? ` · answers ${esc(o.related_id)}` : ""} · From QWELL</p>
      ${approved ? `
        <div class="outbox-result" role="status">
          <p><span aria-hidden="true">📤</span> <b>Recorded in the mock outbox${d.outbox?.id ? ` as ${esc(d.outbox.id)}` : ""}. Not sent.</b></p>
          <p class="small">Status: <code>${esc(d.outbox?.status || "recorded_not_sent")}</code>. Nothing is ever sent from this prototype.</p>
          ${(d.outbox?.warnings || []).map((w) => `<p class="small warn">⚠️ ${esc(w)}</p>`).join("")}
        </div>
        <p class="draft-subject"><b>Subject:</b> ${esc(d.draft?.subject)}</p>
        <div class="draft-body">${esc(d.draft?.body).replace(/\n/g, "<br>")}</div>` : `
        <form id="draft-form" novalidate>
          <label class="field-label" for="draft-subject">Subject</label>
          <input id="draft-subject" name="subject" type="text" value="${esc(d.draft?.subject)}">
          <label class="field-label" for="draft-body">Message</label>
          <textarea id="draft-body" name="body" rows="12">${esc(d.draft?.body)}</textarea>
          ${(d.draft?.checks || []).length ? `<ul class="checks small">${d.draft.checks.map((c) => `<li><span aria-hidden="true">☑️</span> ${esc(c)}</li>`).join("")}</ul>` : ""}
          ${d.approval_status === "held" ? `<p class="chip">On hold. Approve when you're ready.</p>` : ""}
          <p class="small muted">Approving records this in the mock outbox. Permissions are checked again right before it's recorded. Nothing is sent.</p>
          <div class="draft-actions">
            <button class="btn primary big" type="submit" id="approve-btn">Approve → outbox</button>
            ${d.approval_status !== "held" ? `<button class="btn ghost" type="button" id="hold-btn">Hold</button>` : ""}
            <button class="btn ghost" type="button" id="revert-btn">Undo my edits</button>
          </div>
          <p id="draft-error" class="draft-error" role="alert" hidden></p>
        </form>`}
    </section>`;
}

function wireSources(main) {
  main.querySelectorAll("[data-source]").forEach((btn) => btn.addEventListener("click", async () => {
    const id = btn.dataset.source;
    const slot = main.querySelector(`.source-detail[data-for="${CSS.escape(id)}"]`);
    slot.textContent = " Loading…";
    const r = await api.publicSource(id);
    slot.textContent = r.ok
      ? ` · ${r.data.title || ""}${r.data.published ? ` (${shortDate(r.data.published)})` : ""}${r.data.source_type ? ` · ${r.data.source_type}` : ""}`
      : " · Couldn't load this source.";
  }));
}

function wireDraft(main, d) {
  const form = main.querySelector("#draft-form");
  const hold = main.querySelector("#hold-btn");
  if (hold) hold.addEventListener("click", async () => {
    const r = await api.hold(d.relationship_id, "");
    toast(r.ok ? `${d.name} is on hold. Nothing goes out.` : "Couldn't put this on hold.");
    emit("decision-changed");
  });
  if (!form) return;
  const subject = form.querySelector("#draft-subject");
  const body = form.querySelector("#draft-body");
  const err = form.querySelector("#draft-error");
  form.querySelector("#revert-btn").addEventListener("click", () => {
    subject.value = d.draft?.subject || "";
    body.value = d.draft?.body || "";
  });
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    err.hidden = true;
    if (!body.value.trim()) {
      err.textContent = "The message is empty.";
      err.hidden = false;
      return;
    }
    if (/\[[^\]]*\]/.test(subject.value + body.value)) {
      err.textContent = "The draft still has a [placeholder]. Fill it in or remove it before approving. Never say an attachment exists unless it does.";
      err.hidden = false;
      body.focus();
      return;
    }
    const btn = form.querySelector("#approve-btn");
    btn.disabled = true;
    btn.textContent = "Checking permissions…";
    const r = await api.approve(d.relationship_id, { subject: subject.value, body: body.value });
    if (r.ok) {
      toast(r.data?.idempotent ? "Already approved. Nothing new was recorded." : `Recorded in the mock outbox as ${r.data?.outbox?.id}. Not sent.`);
      emit("decision-changed");
      return;
    }
    btn.disabled = false;
    btn.textContent = "Approve → outbox";
    const reason = r.data?.message || r.data?.reason || r.data?.error || `HTTP ${r.status}`;
    err.textContent = r.status === 409 ? `Blocked, nothing recorded: ${reason}` : `Couldn't approve: ${reason}`;
    err.hidden = false;
  });
}

export async function renderDetail(main, store, id) {
  const d = store.find(id);
  if (!d) {
    main.innerHTML = `
      <p><a class="btn ghost" href="#/">← Back to today</a></p>
      <div class="panel empty"><h1>Not in today's queue</h1>
      <p>This relationship isn't visible at the current scenario time.</p></div>`;
    return;
  }
  const isAlex = d.relationship_id === "P-ALEX";
  main.innerHTML = `
    <p><a class="btn ghost" href="#/">← Back to today</a></p>
    <header class="detail-head">
      <h1>${esc(d.name)}</h1>
      <p class="muted">${esc(d.subtitle || d.type)}</p>
      <div>${routingChip(d.routing)}<span class="chip lav">${esc(STAGE_WORDS[d.stage] || d.stage)}</span></div>
      <p class="detail-reason">${esc(d.decision_reason)}</p>
    </header>
    ${isAlex ? `<div id="alex-slot" class="alex-slot"></div>` : ""}
    <div class="detail-grid">
      <div class="detail-main">${draftHTML(d)}${evidenceHTML(d)}</div>
      <div class="detail-side">${factsHTML(d)}${isAlex ? "" : permissionsHTML(d)}${historyHTML(d)}</div>
    </div>`;
  wireSources(main);
  wireDraft(main, d);
  if (isAlex) {
    const slot = main.querySelector("#alex-slot");
    try {
      await renderAlexScorecard(slot, d);
    } catch (e) {
      slot.innerHTML = `<div class="panel error-box">Couldn't load Alex's live record: ${esc(e.message)}</div>`;
    }
  }
}
