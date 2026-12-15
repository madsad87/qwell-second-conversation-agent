// Director digest: the morning in a few sentences, short enough to read aloud. Built only from decision objects.
import type { Decision } from "../types";
import { dayDate } from "./format";

const NUMBER_WORDS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten"];

function count(n: number, one: string, many: string): string {
  return `${NUMBER_WORDS[n] ?? String(n)} ${n === 1 ? one : many}`;
}

function names(list: Decision[], max = 3): string {
  const shown = list.slice(0, max).map((d) => d.name);
  const rest = list.length - shown.length;
  if (rest > 0) shown.push(`${rest} more`);
  if (shown.length <= 1) return shown.join("");
  return `${shown.slice(0, -1).join(", ")} and ${shown[shown.length - 1]}`;
}

export function digest(decisions: Decision[]): string[] {
  const ready = decisions.filter((d) => d.routing === "ready_for_review" && d.approval_status !== "approved");
  const judgment = decisions.filter((d) => d.routing === "needs_judgment");
  const later = decisions.filter((d) => d.routing === "scheduled_later");
  const protectedOnes = decisions.filter((d) => d.routing === "suppressed");
  const approved = decisions.filter((d) => d.approval_status === "approved");
  const due = decisions
    .filter((d) => d.due_date && d.routing !== "suppressed" && d.next_action)
    .sort((a, b) => (a.due_date ?? "").localeCompare(b.due_date ?? ""))[0];

  const lines: string[] = [];
  lines.push(
    ready.length
      ? `${count(ready.length, "draft is", "drafts are")} ready for you to approve: ${names(ready)}.`
      : "No drafts are waiting for you.",
  );
  if (judgment.length)
    lines.push(`${count(judgment.length, "conversation needs", "conversations need")} your call: ${names(judgment)}.`);
  if (due) lines.push(`Next due: ${due.next_action} for ${due.name}, ${dayDate(due.due_date)}.`);
  if (later.length)
    lines.push(`${count(later.length, "relationship comes back later on its own date", "relationships come back later on their own dates")}.`);
  if (protectedOnes.length)
    lines.push(`${names(protectedOnes)} ${protectedOnes.length === 1 ? "is" : "are"} protected by an opt-out or the do-not-contact list, so no message was written.`);
  if (approved.length) lines.push(`${count(approved.length, "message was", "messages were")} approved and recorded, never sent.`);
  return lines;
}
