// Small shared building blocks. Every status is an icon plus words.
import type { ReactNode } from "react";
import { CheckCircle2, Scale, CalendarClock, ShieldBan, type LucideIcon } from "lucide-react";
import type { Evidence, Routing } from "../types";
import { ROUTING, initials, shortDate, tint } from "../lib/format";

export const ROUTING_ICON: Record<Routing, LucideIcon> = {
  ready_for_review: CheckCircle2,
  needs_judgment: Scale,
  scheduled_later: CalendarClock,
  suppressed: ShieldBan,
};

export function StatusPill({ routing, short = false }: { routing: Routing; short?: boolean }) {
  const r = ROUTING[routing];
  const Icon = ROUTING_ICON[routing];
  return (
    <span className={`pill tone-${r.tone}`}>
      <Icon aria-hidden="true" />
      {short ? r.short : r.label}
    </span>
  );
}

export function Pill({ tone = "neutral", icon: Icon, children }: { tone?: string; icon?: LucideIcon; children: ReactNode }) {
  return (
    <span className={`pill tone-${tone}`}>
      {Icon && <Icon aria-hidden="true" />}
      {children}
    </span>
  );
}

export function Avatar({ id, name, large = false }: { id: string; name: string; large?: boolean }) {
  return (
    <span className={`avatar ${large ? "avatar-lg" : ""} tint-${tint(id)}`} aria-hidden="true">
      {initials(name)}
    </span>
  );
}

/** Exact words, with who said them, when, and the source record. */
export function Quote({ ev, children }: { ev: Evidence; children?: ReactNode }) {
  return (
    <figure className="quote">
      <q>{ev.quote}</q>
      <figcaption>
        {ev.from_role ? `${ev.from_role} · ` : ""}
        {shortDate(ev.date || ev.at)} · source {ev.source_id}
        {children}
      </figcaption>
    </figure>
  );
}

export function SectionTitle({ icon: Icon, children, id }: { icon?: LucideIcon; children: ReactNode; id?: string }) {
  return (
    <h3 className="section-title t-label" id={id}>
      {Icon && <Icon aria-hidden="true" />}
      {children}
    </h3>
  );
}
