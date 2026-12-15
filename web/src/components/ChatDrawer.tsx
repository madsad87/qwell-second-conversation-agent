// Text chat drawer. Answers come from /api/chat, which only reads today's decision objects.
// Chat never approves, holds or sends anything: it only answers and links to the relationship.
import { useEffect, useId, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { AlertCircle, ArrowRight, ArrowUp, MessageCircle, X } from "lucide-react";
import { api } from "../api";
import { useDashboard } from "../lib/store";
import type { Evidence } from "../types";
import { Quote } from "./ui";
import "./ChatDrawer.css";

export const CHAT_SUGGESTIONS = ["Who needs me today?", "Why was Cedar suppressed?", "What's due before Friday?"];

const SLIDE_MS = 240;
const NARROW = "(max-width: 720px)";

type Message =
  | { id: number; kind: "me"; text: string }
  | { id: number; kind: "agent"; text: string; evidence: Evidence[]; relationshipId?: string; source?: string }
  | { id: number; kind: "error"; text: string };
type NewMessage = Message extends infer M ? (M extends Message ? Omit<M, "id"> : never) : never;

function matches(query: string): boolean {
  return typeof window !== "undefined" && typeof window.matchMedia === "function" && window.matchMedia(query).matches;
}

export function ChatDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { decisions, select } = useDashboard();
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  // `shown` drives the hidden attribute; `entered` drives the slide class, so closing can animate out first.
  const [shown, setShown] = useState(open);
  const [entered, setEntered] = useState(open);
  const nextId = useRef(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const logRef = useRef<HTMLDivElement>(null);
  const titleId = useId();
  const noteId = useId();
  const inputId = useId();

  useEffect(() => {
    if (open) {
      setShown(true);
      const raf = window.requestAnimationFrame(() => setEntered(true));
      return () => window.cancelAnimationFrame(raf);
    }
    setEntered(false);
    const delay = matches("(prefers-reduced-motion: reduce)") ? 0 : SLIDE_MS;
    const t = window.setTimeout(() => setShown(false), delay);
    return () => window.clearTimeout(t);
  }, [open]);

  // Focus moves to the question box once the drawer is actually visible.
  useEffect(() => {
    if (open && shown) inputRef.current?.focus();
  }, [open, shown]);

  // Keep the newest message in view.
  useEffect(() => {
    const el = logRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, busy]);

  function push(m: NewMessage) {
    const id = nextId.current++;
    setMessages((prev) => [...prev, { ...m, id } as Message]);
  }

  function nameFor(id: string): string {
    return decisions.find((d) => d.relationship_id === id)?.name ?? id;
  }

  async function ask(raw: string) {
    const q = raw.trim();
    if (!q || busy) return;
    push({ kind: "me", text: q });
    setQuestion("");
    setBusy(true);
    let res: Awaited<ReturnType<typeof api.chat>>;
    try {
      res = await api.chat(q);
    } catch {
      res = { ok: false, status: 0, data: null as never };
    }
    const data = res.data;
    if (res.ok && data && typeof data.answer === "string") {
      push({
        kind: "agent",
        text: data.answer || "I don't have an answer for that from today's queue.",
        evidence: Array.isArray(data.evidence) ? data.evidence : [],
        relationshipId: data.relationship_id || undefined,
        source: answerSource(data.generated_by, data.fallback_reason),
      });
    } else {
      const why = res.status ? `The server answered ${res.status}.` : "The dashboard server didn't answer.";
      const detail = typeof data?.message === "string" && data.message ? ` ${data.message}` : "";
      push({ kind: "error", text: `I couldn't answer that just now. ${why}${detail} Try again in a moment.` });
    }
    setBusy(false);
    inputRef.current?.focus();
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    void ask(question);
  }

  function onKeyDown(e: KeyboardEvent) {
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      onClose();
    }
  }

  function openRelationship(id: string) {
    select(id);
    if (matches(NARROW)) onClose();
  }

  const empty = messages.length === 0;

  return (
    <>
      <div className={`chat-scrim${entered ? " chat-is-open" : ""}`} hidden={!shown} aria-hidden="true" onClick={onClose} />
      <aside
        id="chat-drawer"
        className={`chat-drawer${entered ? " chat-is-open" : ""}`}
        role="dialog"
        aria-modal="false"
        aria-labelledby={titleId}
        aria-describedby={noteId}
        hidden={!shown}
        inert={!open}
        onKeyDown={onKeyDown}
      >
        <header className="chat-head">
          <div className="chat-head-text">
            <h2 id={titleId} className="chat-title t-title">
              Ask about today
            </h2>
            <p id={noteId} className="chat-note t-small muted">
              Answers come only from today's queue and its evidence. Chat can't approve or send anything.
            </p>
          </div>
          <button type="button" className="btn btn-quiet btn-icon chat-close" aria-label="Close chat" onClick={onClose}>
            <X aria-hidden="true" />
          </button>
        </header>

        <div
          ref={logRef}
          className="chat-log"
          role="log"
          aria-live="polite"
          aria-relevant="additions"
          aria-labelledby={titleId}
          aria-busy={busy}
          tabIndex={0}
        >
          {empty && (
            <div className="chat-empty">
              <span className="chat-empty-icon" aria-hidden="true">
                <MessageCircle />
              </span>
              <p className="t-body">
                Ask who needs you today, or about one relationship by name. Every answer shows the exact words behind it.
              </p>
              <div className="chat-chips" role="group" aria-label="Suggested questions">
                {CHAT_SUGGESTIONS.map((q) => (
                  <button key={q} type="button" className="chat-chip" disabled={busy} onClick={() => void ask(q)}>
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m) => {
            if (m.kind === "me") {
              return (
                <div key={m.id} className="chat-msg chat-msg-me">
                  <p className="chat-bubble chat-bubble-me">{m.text}</p>
                </div>
              );
            }
            if (m.kind === "error") {
              return (
                <div key={m.id} className="chat-msg chat-msg-agent">
                  <p className="chat-bubble chat-bubble-error" role="alert">
                    <AlertCircle aria-hidden="true" />
                    <span>{m.text}</span>
                  </p>
                </div>
              );
            }
            return (
              <div key={m.id} className="chat-msg chat-msg-agent">
                <div className="chat-bubble chat-bubble-agent">
                  <p className="chat-answer">{m.text}</p>
                  {m.source && <p className="t-small faint chat-source">{m.source}</p>}
                  {m.evidence.length > 0 && (
                    <div className="chat-evidence">
                      <p className="t-eyebrow">Evidence</p>
                      {m.evidence.map((ev, i) => (
                        <Quote key={`${ev.source_id}-${i}`} ev={ev} />
                      ))}
                    </div>
                  )}
                  {m.relationshipId && (
                    <button
                      type="button"
                      className="btn btn-ghost chat-open-rel"
                      onClick={() => openRelationship(m.relationshipId as string)}
                    >
                      Open {nameFor(m.relationshipId)}
                      <ArrowRight aria-hidden="true" />
                    </button>
                  )}
                </div>
              </div>
            );
          })}

          {busy && (
            <div className="chat-msg chat-msg-agent">
              <p className="chat-bubble chat-bubble-agent chat-thinking">
                <span className="chat-dots" aria-hidden="true">
                  <i />
                  <i />
                  <i />
                </span>
                Checking today's queue…
              </p>
            </div>
          )}
        </div>

        <form className="chat-composer" onSubmit={onSubmit} noValidate>
          <label htmlFor={inputId} className="chat-sr">
            Your question
          </label>
          <div className="chat-composer-row">
            <input
              ref={inputRef}
              id={inputId}
              className="input chat-input"
              type="text"
              name="question"
              autoComplete="off"
              maxLength={500}
              placeholder="e.g. What did Juniper ask for?"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
            <button type="submit" className="btn btn-dark btn-icon chat-send" aria-label="Ask" disabled={busy}>
              <ArrowUp aria-hidden="true" />
            </button>
          </div>
        </form>
      </aside>
    </>
  );
}

/** Says who wrote an answer, so nobody mistakes the built-in rules for Claude. */
export function answerSource(generatedBy?: string, fallbackReason?: string): string | undefined {
  if (generatedBy === "claude") return "Answered by Claude from today's evidence";
  if (generatedBy === "rules")
    return fallbackReason ? "Built-in answer (Claude couldn't answer this time)" : "Built-in answer";
  return undefined;
}
