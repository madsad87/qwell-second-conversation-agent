import { describe, expect, it } from "vitest";
import {
  SNAPSHOT_KEY,
  advanceSnapshots,
  buildAlexView,
  diffSnapshots,
  diffWithStored,
  snapshotOf,
  timelineItems,
  type AlexEvent,
  type AlexProfileData,
} from "./alex";

// Shaped like samples/alex-profile-2026-12-14.json (trimmed).
const profile: AlexProfileData = {
  as_of: "2026-12-14T09:00:00-06:00",
  person: { name: "Alex Reyes", pronouns: "they/them", zip: "78702" },
  state: {
    volunteer: {
      status: "active",
      availability: { minutes_per_week: 15, when: "weekday evenings", reason: "started a new job" },
      tasks: {
        "newsletter-proofread-december": {
          title: "Proofread the December newsletter",
          estimated_minutes: 30,
          offered_at: "2026-11-10T10:05:00-06:00",
          accepted_at: "2026-11-10T19:22:00-06:00",
          completed_at: "2026-11-17T20:48:00-06:00",
          actual_minutes: 35,
          thanked_at: "2026-11-18T09:30:00-06:00",
        },
      },
    },
    contact: {
      preferred_channel: "email",
      preferences: {
        fundraising_appeals: { status: "paused", since: "2026-12-08T07:50:00-06:00" },
        program_updates: { status: "opted_in", since: "2026-11-02T08:40:00-06:00" },
        volunteer_asks: { status: "opted_in", since: "2026-11-02T08:40:00-06:00" },
        event_invites: { status: "no_record", since: null },
      },
    },
    giving: {
      platform: "ActBlue for Charities",
      recurring_monthly_usd: 25,
      gifts: {
        "DEMO-AX-1201": {
          gift_ref: "DEMO-AX-1201",
          date: "2026-12-01",
          amount_usd: 25,
          recurring: "monthly",
          platform: "ActBlue for Charities",
          note: "Listed twice in the platform export. It is one gift.",
        },
        "DEMO-AX-1103": {
          gift_ref: "DEMO-AX-1103",
          date: "2026-11-03",
          amount_usd: 25,
          recurring: "monthly",
          platform: "ActBlue for Charities",
        },
      },
      capacity: {
        category: "interest_in_larger_gift",
        stated_amount: null,
        evidence: "Said on Dec 3 they might be able to give more at the end of the year. No amount given.",
      },
    },
  },
};

const events: AlexEvent[] = [
  { event_id: "AX-15", at: "2026-12-10T18:30:00-06:00", kind: "survey_mention", subject: "The GREATER survey" },
  { event_id: "AX-01", at: "2026-11-02T08:40:00-06:00", kind: "signup", channel: "web_form" },
  { event_id: "AX-02", at: "2026-11-03T12:14:00-06:00", kind: "gift", refs: { gift_ref: "DEMO-AX-1103" } },
  { event_id: "AX-03", at: "2026-11-03T12:14:00-06:00", kind: "receipt_sent", refs: { gift_ref: "DEMO-AX-1103" } },
  { event_id: "AX-04", at: "2026-11-10T10:05:00-06:00", kind: "task_offered" },
  { event_id: "AX-05", at: "2026-11-10T19:22:00-06:00", kind: "reply", in_reply_to: "AX-04" },
  { event_id: "AX-08", at: "2026-11-24T21:10:00-06:00", kind: "availability_change" },
  { event_id: "AX-09", at: "2026-12-01T06:12:00-06:00", kind: "gift", refs: { gift_ref: "DEMO-AX-1201" } },
  { event_id: "AX-11", at: "2026-12-01T08:00:00-06:00", kind: "appeal_sent", subject: "It's Giving Tuesday" },
  { event_id: "AX-12", at: "2026-12-03T19:05:00-06:00", kind: "giving_interest" },
  { event_id: "AX-14", at: "2026-12-08T07:50:00-06:00", kind: "preference_change" },
];

const decision = { next_action: "Approve the program update draft", owner: "Program lead", due_date: "2026-12-16" };

function memoryStorage() {
  const m = new Map<string, string>();
  return {
    getItem: (k: string) => (m.has(k) ? m.get(k)! : null),
    setItem: (k: string, v: string) => void m.set(k, v),
    raw: m,
  };
}

describe("buildAlexView: at a glance", () => {
  const view = buildAlexView(profile, events, decision);
  const row = (k: string) => view.glance.find((r) => r.key === k);

  it("shows the monthly gift and platform from the API", () => {
    expect(row("Monthly gift")?.value).toBe("$25 a month");
    expect(row("Monthly gift")?.sub).toEqual(["ActBlue for Charities"]);
  });

  it("counts and totals the recorded gifts", () => {
    expect(row("Gifts recorded")?.value).toBe("2 gifts · $50 total");
  });

  it("shows duplicate rows caught only for a gift note that says listed twice", () => {
    expect(row("Duplicate rows caught")?.value).toBe("1 gift listed twice, counted once");
    expect(row("Duplicate rows caught")?.sub?.[0]).toContain("Dec 1 gift DEMO-AX-1201");
    const noDupes = structuredClone(profile);
    delete noDupes.state!.giving!.gifts!["DEMO-AX-1201"].note;
    expect(buildAlexView(noDupes, events, decision).glance.some((r) => r.key === "Duplicate rows caught")).toBe(false);
  });

  it("states capacity as an evidence kind, never an amount or score", () => {
    const cap = row("Capacity evidence")!;
    expect(cap.value).toBe("Interest in a larger gift");
    expect(cap.sub).toContain("No amount stated. Never inferred.");
    expect(cap.value).not.toMatch(/\d/);
  });

  it("dates the volunteer time from the latest availability_change event", () => {
    const vol = row("Volunteer time")!;
    expect(vol.value).toBe("About 15 min a week, weekday evenings");
    expect(vol.sub).toEqual(["Changed Nov 24 · started a new job"]);
  });

  it("shows the next human action with owner and due date", () => {
    expect(row("Next human action")?.value).toBe(decision.next_action);
    expect(row("Next human action")?.sub).toEqual(["Owner: Program lead · by Dec 16"]);
  });
});

describe("permission rows", () => {
  it("lists every purpose with words, in a stable order", () => {
    const view = buildAlexView(profile, events, decision);
    expect(view.permissions.map((p) => [p.label, p.text, p.on])).toEqual([
      ["Fundraising appeals", "Paused Dec 8", false],
      ["Program updates", "On since Nov 2", true],
      ["Volunteer asks", "On since Nov 2", true],
      ["Event invites", "No record — ask first", false],
    ]);
  });
});

describe("timeline sentences", () => {
  const items = timelineItems(profile, events);
  const byId = (id: string) => items.find((i) => i.id === id);

  it("sorts by time and folds receipts into the gift line", () => {
    expect(items[0].id).toBe("AX-01");
    expect(items.some((i) => i.id === "AX-03")).toBe(false);
    expect(byId("AX-02")).toMatchObject({
      date: "Nov 3",
      text: "First $25 monthly gift received through ActBlue for Charities.",
      aside: "Platform sent the receipt.",
    });
  });

  it("notes the duplicate on the second gift", () => {
    expect(byId("AX-09")?.text).toBe(
      "$25 monthly gift received through ActBlue for Charities. Listed twice in the export, counted once.",
    );
  });

  it("writes one plain sentence per event kind", () => {
    expect(byId("AX-01")?.text).toBe("Signed up to volunteer on the web form.");
    expect(byId("AX-04")?.text).toBe("QWELL offered a first task: Proofread the December newsletter (about 30 min).");
    expect(byId("AX-05")?.text).toBe("Said yes to the task: Proofread the December newsletter.");
    expect(byId("AX-08")?.text).toBe("Time changed to about 15 min a week (started a new job).");
    expect(byId("AX-11")?.text).toBe("QWELL sent a fundraising appeal: “It's Giving Tuesday”.");
    expect(byId("AX-12")?.text).toBe("Said they might give more later. No amount stated.");
    expect(byId("AX-14")?.text).toBe("Asked us to pause fundraising appeals. Program updates and volunteer asks stay on.");
  });

  it("never links the survey mention to survey data", () => {
    expect(byId("AX-15")?.text).toBe("Mentioned the wellbeing survey. Not linked to any survey response, by design.");
  });
});

describe("what changed since you last looked", () => {
  const earlier: AlexProfileData = structuredClone(profile);
  earlier.as_of = "2026-12-05T09:00:00-06:00";
  earlier.state!.contact!.preferences!.fundraising_appeals = { status: "opted_in", since: "2026-11-03T12:14:00-06:00" };
  const earlierEvents = events.filter((e) => e.at < "2026-12-05");

  it("is a first look with no stored snapshot, and stores it", () => {
    const s = memoryStorage();
    const r = diffWithStored(snapshotOf(earlier, earlierEvents), s);
    expect(r).toEqual({ changes: [], firstLook: true, previousAsOf: null });
    expect(JSON.parse(s.raw.get(SNAPSHOT_KEY)!).snap.as_of).toBe(earlier.as_of);
  });

  it("diffs against the previous clock time and stays stable when re-run at the same as_of", () => {
    const s = memoryStorage();
    diffWithStored(snapshotOf(earlier, earlierEvents), s);
    const now = snapshotOf(profile, events);
    const first = diffWithStored(now, s);
    const again = diffWithStored(now, s); // StrictMode double effect / refetch at same clock
    expect(again).toEqual(first);
    expect(first.firstLook).toBe(false);
    expect(first.previousAsOf).toBe(earlier.as_of);
    expect(first.changes).toContainEqual({ what: "Fundraising appeals", before: "On since Nov 3", after: "Paused Dec 8" });
    const tl = first.changes.find((c) => c.what === "Timeline")!;
    expect(tl.after).toMatch(/\(\d+ new\)$/);
    const stored = JSON.parse(s.raw.get(SNAPSHOT_KEY)!);
    expect(stored.snap.as_of).toBe(profile.as_of);
    expect(stored.prev.as_of).toBe(earlier.as_of);
  });

  it("reports no changes for identical snapshots", () => {
    const snap = snapshotOf(profile, events);
    expect(diffSnapshots(snap, { ...snap, as_of: "2026-12-15T09:00:00-06:00" })).toEqual([]);
    const { result } = advanceSnapshots({ snap, prev: null }, snap);
    expect(result.firstLook).toBe(true);
  });

  it("survives broken storage contents", () => {
    const s = memoryStorage();
    s.setItem(SNAPSHOT_KEY, "{not json");
    expect(diffWithStored(snapshotOf(profile, events), s).firstLook).toBe(true);
  });
});
