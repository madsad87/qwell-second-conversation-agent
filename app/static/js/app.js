// App shell: hash router, scenario clock control, shared state.
import { api } from "./api.js";
import { esc, scenarioTime, toast, emit, on } from "./ui.js";
import { renderQueue } from "./queue.js";
import { renderDetail } from "./detail.js";
import { mountChat } from "./chat.js";

const main = document.getElementById("main");

/** Shared state every view reads. */
export const store = {
  payload: null, // { source, as_of, mock_api_reachable, decisions }
  clock: null, // GET /clock body
  get decisions() { return this.payload?.decisions ?? []; },
  find(id) { return this.decisions.find((d) => d.relationship_id === id); },
  async refresh() {
    const [dec, clk] = await Promise.all([api.decisions(), api.clock()]);
    this.payload = dec.ok ? dec.data : { decisions: [], error: dec.data?.error || `HTTP ${dec.status}` };
    this.clock = clk.ok ? clk.data : null;
    renderClock();
    emit("data", this);
    return this;
  },
};

// The demo's "event day" moment: after Juniper's 9:40 am reply (PN14) has arrived.
export const EVENT_DAY_DEMO_TIME = "2026-12-14T10:00:00-06:00";

function renderClock() {
  const el = document.getElementById("clock");
  const c = store.clock;
  if (!c) {
    el.innerHTML = `<span class="now" title="Start it with: python mock-api/server.py">⚠️ Mock API not reachable</span>`;
    return;
  }
  const now = new Date(c.now).getTime();
  const jumps = [{ name: "Event day, 10 am (after Juniper's reply)", to: EVENT_DAY_DEMO_TIME }, ...c.suggested_jumps
    .filter((j) => j.name !== "start")
    .map((j) => ({ name: j.name.replace(/_/g, " "), to: j.to, what: j.what_you_see }))]
    .filter((j) => new Date(j.to).getTime() > now)
    .sort((a, b) => new Date(a.to) - new Date(b.to));
  el.innerHTML = `
    <span class="now" title="Scenario clock (mock API). It only moves forward.">🕘 ${esc(scenarioTime(c.now))}</span>
    <label class="sr-only" for="jump">Move the scenario clock to</label>
    <select id="jump" aria-label="Move the scenario clock to">
      <option value="">Move clock to…</option>
      ${jumps.map((j) => `<option value="${esc(j.to)}" title="${esc(j.what || "")}">${esc(j.name)} · ${esc(scenarioTime(j.to))}</option>`).join("")}
    </select>
    <button class="btn ghost" type="button" id="reset-demo" title="Clears approvals, empties the mock outbox and resets the clock">↺ Reset demo</button>`;
  el.querySelector("#jump").addEventListener("change", async (e) => {
    if (!e.target.value) return;
    await moveClock(e.target.value);
  });
  el.querySelector("#reset-demo").addEventListener("click", async () => {
    if (!confirm("Reset the demo? This clears approvals here, empties the mock outbox and moves the clock back to Nov 2.")) return;
    const r = await api.resetDemo();
    toast(r.ok ? "Demo reset. Clock is back at Nov 2." : "Reset failed. Is the mock API running?");
    await store.refresh();
    route();
  });
}

export async function moveClock(to) {
  const r = await api.advanceClock(to);
  if (r.ok) {
    const n = r.data?.story_events_now_visible?.length;
    toast(`Clock moved to ${scenarioTime(r.data?.now || to)}${n ? ` · ${n} new story events` : ""}`);
  } else {
    toast(r.data?.error ? `Clock didn't move: ${r.data.error}` : "Clock didn't move.");
  }
  await store.refresh();
  emit("clock", store.clock);
  route();
}

async function route() {
  const hash = location.hash || "#/";
  const m = hash.match(/^#\/r\/([\w-]+)/);
  if (m) {
    await renderDetail(main, store, decodeURIComponent(m[1]));
  } else {
    await renderQueue(main, store);
  }
}

window.addEventListener("hashchange", () => { route(); main.focus({ preventScroll: true }); window.scrollTo(0, 0); });
on("decision-changed", async () => { await store.refresh(); route(); });
on("move-clock", (to) => moveClock(to));

(async function start() {
  main.innerHTML = `<div class="panel loading">Loading today's queue…</div>`;
  await store.refresh();
  mountChat(document.getElementById("chat-panel"), document.getElementById("chat-toggle"), store);
  route();
})();
