import { useState, type FormEvent } from "react";
import { Send, PauseCircle, Undo2, AlertTriangle, CheckCircle2, Mail, Info } from "lucide-react";
import { useDashboard } from "../lib/store";
import { PURPOSE_WORDS } from "../lib/format";
import { api } from "../api";
import { Pill } from "./ui";
import type { Decision } from "../types";

/** Anything in [square brackets] is a placeholder a person must fill in or remove. */
export const PLACEHOLDER = /\[[^\]]*\]/;

export function DraftEditor({ d }: { d: Decision }) {
  const { refresh, toast } = useDashboard();
  const original = { subject: d.draft?.subject ?? "", body: d.draft?.body ?? "" };
  const [subject, setSubject] = useState(original.subject);
  const [body, setBody] = useState(original.body);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const o = d.outreach;
  const edited = subject !== original.subject || body !== original.body;
  const hasPlaceholder = PLACEHOLDER.test(subject + body);

  if (d.approval_status === "approved") {
    return (
      <div className="card action-card">
        <div className="callout tone-ready" role="status">
          <CheckCircle2 aria-hidden="true" />
          <div>
            <p className="t-label">
              Approved. Recorded in the mock outbox{d.outbox?.id ? ` as ${d.outbox.id}` : ""}. Not sent.
            </p>
            <p className="t-small">
              Status <code>{d.outbox?.status ?? "recorded_not_sent"}</code>. Nothing is ever sent from this prototype.
            </p>
            {(d.outbox?.warnings ?? []).map((w) => (
              <p key={w} className="t-small">
                Warning: {w}
              </p>
            ))}
          </div>
        </div>
        <div className="message-preview">
          <p className="t-small muted">
            To {o?.to} · {PURPOSE_WORDS[o?.purpose ?? ""] ?? o?.purpose}
          </p>
          <p className="t-label message-subject">{d.draft?.subject}</p>
          <p className="message-body">{d.draft?.body}</p>
        </div>
      </div>
    );
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!body.trim()) return setError("The message is empty.");
    if (hasPlaceholder)
      return setError(
        "The draft still has a [placeholder]. Fill it in or remove it first. Never say an attachment exists unless it does.",
      );
    setBusy(true);
    const r = await api.approve(d.relationship_id, { subject, body });
    setBusy(false);
    if (r.ok) {
      toast(r.data.idempotent ? "Already approved. Nothing new was recorded." : `Recorded in the mock outbox as ${r.data.outbox?.id}. Not sent.`);
      await refresh();
      return;
    }
    const reason = r.data?.message || r.data?.reason || r.data?.error || `HTTP ${r.status}`;
    setError(r.status === 409 ? `Blocked, nothing recorded: ${reason}` : `Couldn't approve: ${reason}`);
  };

  const hold = async () => {
    const r = await api.hold(d.relationship_id);
    toast(r.ok ? `${d.name} is on hold. Nothing goes out.` : "Couldn't put this on hold.");
    await refresh();
  };

  return (
    <form className="card action-card draft" onSubmit={submit} noValidate aria-labelledby="draft-title">
      <div className="draft-head">
        <h3 className="t-label draft-title" id="draft-title">
          <Mail aria-hidden="true" /> Draft for your review
        </h3>
        {d.approval_status === "held" && (
          <Pill tone="neutral" icon={PauseCircle}>
            On hold
          </Pill>
        )}
      </div>
      <p className="t-small muted draft-to">
        To <strong>{o?.to}</strong> · {PURPOSE_WORDS[o?.purpose ?? ""] ?? o?.purpose}
        {o?.related_id ? ` · answers ${o.related_id}` : ""} · from QWELL
      </p>

      <div className="field">
        <label htmlFor="draft-subject">Subject</label>
        <input id="draft-subject" className="input" value={subject} onChange={(e) => setSubject(e.target.value)} />
      </div>
      <div className="field">
        <label htmlFor="draft-body">Message</label>
        <textarea
          id="draft-body"
          className="textarea"
          value={body}
          onChange={(e) => setBody(e.target.value)}
          aria-invalid={hasPlaceholder || undefined}
          aria-describedby="draft-checks"
        />
      </div>

      <ul className="checks t-small" id="draft-checks">
        {hasPlaceholder && (
          <li className="check-warn">
            <AlertTriangle aria-hidden="true" /> Fill in or remove the [placeholder] before approving.
          </li>
        )}
        {(d.draft?.checks ?? []).map((c) => (
          <li key={c}>
            <Info aria-hidden="true" /> {c}
          </li>
        ))}
      </ul>

      {error && (
        <p className="draft-error" role="alert">
          <AlertTriangle aria-hidden="true" /> {error}
        </p>
      )}

      <div className="draft-actions">
        <button type="submit" className="btn btn-primary" disabled={busy}>
          <Send aria-hidden="true" />
          {busy ? "Checking permissions…" : "Approve to outbox"}
        </button>
        {d.approval_status !== "held" && (
          <button type="button" className="btn btn-ghost" onClick={hold} disabled={busy}>
            <PauseCircle aria-hidden="true" /> Hold
          </button>
        )}
        {edited && (
          <button
            type="button"
            className="btn btn-quiet"
            onClick={() => {
              setSubject(original.subject);
              setBody(original.body);
            }}
          >
            <Undo2 aria-hidden="true" /> Undo edits
          </button>
        )}
      </div>
      <p className="t-small faint draft-foot">
        Approving records the message in the mock outbox. Permissions are checked again right before it's recorded. Nothing
        is sent.
      </p>
    </form>
  );
}
