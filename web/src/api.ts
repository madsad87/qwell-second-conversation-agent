// Every read and write goes through the dashboard API (app/server.py).
// The browser never talks to the mock API or Claude directly, and never sees a key.
import type { ChatAnswer, Clock, CostReport, DecisionsPayload, OutboxListing, OutboxRecord } from "./types";

export interface ApiResult<T> {
  ok: boolean;
  status: number;
  data: T;
}

async function call<T>(method: "GET" | "POST", path: string, body?: unknown): Promise<ApiResult<T>> {
  try {
    const res = await fetch(path, {
      method,
      headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    let data: unknown = null;
    try {
      data = await res.json();
    } catch {
      /* empty body */
    }
    return { ok: res.ok, status: res.status, data: data as T };
  } catch (err) {
    return { ok: false, status: 0, data: { error: (err as Error).message } as T };
  }
}

export type ErrorBody = { error?: string; message?: string; reason?: string; refused?: boolean };

export const api = {
  decisions: () => call<DecisionsPayload & ErrorBody>("GET", "/api/decisions"),
  approve: (id: string, draft: { subject: string; body: string }) =>
    call<{ outbox?: OutboxRecord; idempotent?: boolean; message?: string } & ErrorBody>(
      "POST",
      `/api/decisions/${encodeURIComponent(id)}/approve`,
      draft,
    ),
  hold: (id: string, note = "") => call<ErrorBody>("POST", `/api/decisions/${encodeURIComponent(id)}/hold`, { note }),
  chat: (question: string) => call<ChatAnswer & ErrorBody>("POST", "/api/chat", { question }),
  resetDemo: () => call<{ ok: boolean } & ErrorBody>("POST", "/api/reset", {}),

  // Read-only pass-through to the starter-pack mock API (plus clock moves).
  clock: () => call<Clock & ErrorBody>("GET", "/api/mock/clock"),
  advanceClock: (to: string) =>
    call<{ now: string; story_events_now_visible?: unknown[] } & ErrorBody>("POST", "/api/mock/clock/advance", { to }),
  alexProfile: () => call<any>("GET", "/api/mock/story/alex/profile"),
  alexStory: () => call<any>("GET", "/api/mock/story/alex"),
  outbox: () => call<OutboxListing & ErrorBody>("GET", "/api/mock/outbox"),
  cost: () => call<CostReport & ErrorBody>("GET", "/api/cost"),
  process: () => call<{ created?: Record<string, number>; already_existing?: Record<string, number> } & ErrorBody>("POST", "/api/process", {}),
  pause: () => call<{ paused?: boolean } & ErrorBody>("POST", "/api/pause", {}),
  resume: () => call<{ paused?: boolean } & ErrorBody>("POST", "/api/resume", {}),
  publicSource: (id: string) =>
    call<{ title?: string; published?: string; source_type?: string } & ErrorBody>(
      "GET",
      `/api/mock/fundraising/public-sources/${encodeURIComponent(id)}`,
    ),
};
