// Text chat panel. Answers come from /api/chat, which only reads today's decision objects.
// Chat never approves, holds or sends anything: it only answers and links to the relationship.
import { api } from "./api.js";
import { esc, quoteHTML } from "./ui.js";

const SUGGESTIONS = ["Who needs me today?", "Why was Cedar suppressed?", "What's due before Friday?"];

export function mountChat(panel, toggleButton, store) {
  if (!panel || !toggleButton) return;

  panel.classList.add("chat-panel");
  panel.innerHTML = `
    <div class="chat-head">
      <div class="chat-head-text">
        <h2 id="chat-title" class="chat-title">Ask in chat</h2>
        <p class="chat-note">Answers come only from today's queue and its evidence. Chat can't approve or send anything.</p>
      </div>
      <button type="button" class="chat-close" aria-label="Close chat"><span aria-hidden="true">✕</span></button>
    </div>
    <div class="chat-transcript" role="log" aria-live="polite" aria-relevant="additions" aria-labelledby="chat-title" tabindex="0">
      <div class="chat-bubble chat-agent">Ask me who needs you today, or about one relationship by name. I'll show the exact words behind every answer.</div>
    </div>
    <div class="chat-suggest" role="group" aria-label="Suggested questions">
      ${SUGGESTIONS.map((q) => `<button type="button" class="chat-chip" data-q="${esc(q)}">${esc(q)}</button>`).join("")}
    </div>
    <form class="chat-form" novalidate>
      <label for="chat-input" class="chat-label">Your question</label>
      <div class="chat-row">
        <input id="chat-input" class="chat-input" type="text" name="question" autocomplete="off"
               maxlength="500" placeholder="e.g. What did Juniper ask for?">
        <button type="submit" class="chat-ask">Ask</button>
      </div>
    </form>`;
  panel.setAttribute("aria-labelledby", "chat-title");

  const transcript = panel.querySelector(".chat-transcript");
  const form = panel.querySelector(".chat-form");
  const input = panel.querySelector(".chat-input");
  const askBtn = panel.querySelector(".chat-ask");
  const chips = panel.querySelectorAll(".chat-chip");
  let busy = false;

  function setOpen(open) {
    panel.hidden = !open;
    toggleButton.setAttribute("aria-expanded", String(open));
    if (open) input.focus();
    else toggleButton.focus();
  }

  toggleButton.addEventListener("click", () => setOpen(panel.hidden));
  panel.querySelector(".chat-close").addEventListener("click", () => setOpen(false));
  panel.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.preventDefault(); setOpen(false); }
  });

  function addBubble(cls, html) {
    const el = document.createElement("div");
    el.className = `chat-bubble ${cls}`;
    el.innerHTML = html;
    transcript.appendChild(el);
    transcript.scrollTop = transcript.scrollHeight;
    return el;
  }

  function nameFor(id) {
    const d = (store?.decisions || []).find((x) => x.relationship_id === id);
    return d ? d.name : id;
  }

  function answerHTML(data) {
    const evidence = Array.isArray(data.evidence) ? data.evidence : [];
    let html = `<p class="chat-answer">${esc(data.answer || "I don't have an answer for that from today's queue.")}</p>`;
    if (evidence.length) {
      html += `<div class="chat-evidence"><p class="chat-evidence-label">Evidence</p>${evidence.map(quoteHTML).join("")}</div>`;
    }
    if (data.relationship_id) {
      html += `<a class="chat-open" href="#/r/${encodeURIComponent(data.relationship_id)}">Open ${esc(nameFor(data.relationship_id))}</a>`;
    }
    return html;
  }

  function setBusy(on) {
    busy = on;
    askBtn.disabled = on;
    chips.forEach((c) => { c.disabled = on; });
    transcript.setAttribute("aria-busy", String(on));
  }

  async function ask(question) {
    const q = String(question || "").trim();
    if (!q || busy) return;
    addBubble("chat-me", esc(q));
    input.value = "";
    setBusy(true);
    const thinking = addBubble("chat-agent chat-thinking", `<span class="chat-dots" aria-hidden="true"><i></i><i></i><i></i></span> Checking today's queue…`);
    let res;
    try {
      res = await api.chat(q);
    } catch {
      res = { ok: false, status: 0, data: null };
    }
    thinking.remove();
    if (res.ok && res.data && typeof res.data.answer === "string") {
      addBubble("chat-agent", answerHTML(res.data));
    } else {
      const why = res.status ? `The server answered ${res.status}.` : "The dashboard server didn't answer.";
      addBubble("chat-agent chat-error", `<span aria-hidden="true">⚠️</span> I couldn't answer that just now. ${esc(why)} Try again in a moment.`);
    }
    setBusy(false);
    input.focus();
  }

  form.addEventListener("submit", (e) => { e.preventDefault(); ask(input.value); });
  chips.forEach((chip) => chip.addEventListener("click", () => ask(chip.dataset.q)));
}
