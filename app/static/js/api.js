// Everything the dashboard reads or writes goes through the dashboard server (app/server.py).
// The browser never talks to the mock API or Claude directly, and never sees a key.

async function call(method, path, body) {
  const res = await fetch(path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  let data = null;
  try { data = await res.json(); } catch { /* empty body */ }
  return { ok: res.ok, status: res.status, data };
}

export const api = {
  /** { source, as_of, mock_api_reachable, decisions: [CONTRACT.md decision objects] } */
  decisions: () => call("GET", "/api/decisions"),
  approve: (id, draft) => call("POST", `/api/decisions/${encodeURIComponent(id)}/approve`, draft),
  hold: (id, note) => call("POST", `/api/decisions/${encodeURIComponent(id)}/hold`, { note }),
  chat: (question) => call("POST", "/api/chat", { question }),
  resetDemo: () => call("POST", "/api/reset", {}),

  // Read-only pass-through to the starter-pack mock API.
  clock: () => call("GET", "/api/mock/clock"),
  advanceClock: (to) => call("POST", "/api/mock/clock/advance", { to }),
  resetClock: () => call("POST", "/api/mock/clock/reset", {}),
  alexProfile: () => call("GET", "/api/mock/story/alex/profile"),
  alexStory: () => call("GET", "/api/mock/story/alex"),
  outbox: () => call("GET", "/api/mock/outbox"),
  publicSource: (id) => call("GET", `/api/mock/fundraising/public-sources/${encodeURIComponent(id)}`),
};
