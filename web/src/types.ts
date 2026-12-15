// CONTRACT.md decision object, plus the fields the dashboard uses (see app/README.md).

export type Routing = "ready_for_review" | "needs_judgment" | "scheduled_later" | "suppressed";
export type Purpose = "fundraising_appeals" | "program_updates" | "volunteer_asks" | "event_invites";
export type PermissionStatus = "opted_in" | "paused" | "opted_out" | "no_record";

export interface Evidence {
  quote: string;
  date: string;
  at?: string;
  source_id: string;
  from_role?: string;
  public_source?: string | null;
}

export interface AuditEvent {
  at: string;
  event: "routed" | "drafted" | "approved" | "held" | "suppressed" | string;
  by: "system" | "person" | string;
  detail?: string | null;
}

export interface Draft {
  subject: string;
  body: string;
  checks?: string[];
}

export interface Outreach {
  to: string;
  channel: "email" | "sms";
  purpose: Purpose | "direct_reply";
  related_id?: string | null;
}

export interface OutboxRecord {
  id: string;
  status: string;
  at?: string;
  warnings?: string[];
}

export interface Decision {
  relationship_id: string;
  type: "business" | "donor" | "volunteer" | "person";
  name: string;
  subtitle?: string;
  stage: string;
  routing: Routing;
  decision_reason: string;
  evidence: Evidence[];
  contact_permissions: Partial<Record<Purpose, PermissionStatus>>;
  next_action: string | null;
  owner: string | null;
  due_date: string | null;
  draft_eligible: boolean;
  approval_status: "none" | "draft" | "approved" | "held";
  audit_history: AuditEvent[];
  outreach?: Outreach;
  draft?: Draft;
  outbox?: OutboxRecord;
  /** The agent layer's own routing for this business, re-run on live notes (app/agent_sync.py). */
  agent_check?: AgentCheck;
}

export interface AgentCheck {
  unavailable?: boolean;
  routing?: Routing;
  decision_reason?: string;
  due_date?: string | null;
  draft_eligible?: boolean;
  agrees?: boolean;
}

export interface DecisionsPayload {
  source?: string;
  as_of?: string | null;
  mock_api_reachable?: boolean;
  agent_checked?: boolean;
  /** True while the agent service is paused (POST /pause). */
  paused?: boolean;
  /** Measured by the agent's data layer at the scenario clock. */
  metrics?: { duplicates_prevented?: number; preferences_reconciled?: number };
  decisions: Decision[];
  error?: string;
}

export interface ClockJump {
  name: string;
  to: string;
  what_you_see?: string;
  reachable?: boolean;
}

export interface Clock {
  now: string;
  start: string;
  event_day: string;
  end: string;
  suggested_jumps: ClockJump[];
}

export interface OutboxListing {
  as_of?: string;
  count?: number;
  items: unknown[];
  suppressed: unknown[];
}

export interface ChatAnswer {
  answer: string;
  evidence: Evidence[];
  relationship_id?: string;
  /** "claude" when Claude wrote the answer; "rules" for the built-in answer (no key, a policy refusal, or a fallback). */
  generated_by?: "claude" | "rules";
  fallback_reason?: string;
}

/** Written by app/measure_cost.py from real Claude API calls. */
export interface CostReport {
  measured_at: string;
  prices_as_of: string;
  what_one_run_is: string;
  models: {
    model: string;
    mean_tokens_per_run: { input: number; output: number };
    mean_cost_per_run_usd: number;
    drafts: number;
    drafts_passing_guardrails: number;
    runs: unknown[];
  }[];
}
