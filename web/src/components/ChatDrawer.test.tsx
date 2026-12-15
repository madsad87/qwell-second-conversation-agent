import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { ChatDrawer, answerSource } from "./ChatDrawer";

const chat = vi.fn();
const select = vi.fn();

vi.mock("../api", () => ({
  api: { chat: (q: string) => chat(q) },
}));

vi.mock("../lib/store", () => ({
  useDashboard: () => ({
    decisions: [{ relationship_id: "rel-juniper", name: "Juniper Ortiz" }],
    select,
  }),
}));

function ask(text: string) {
  const input = screen.getByLabelText("Your question");
  fireEvent.change(input, { target: { value: text } });
  fireEvent.submit(input.closest("form")!);
}

describe("ChatDrawer", () => {
  beforeEach(() => {
    chat.mockReset();
    select.mockReset();
  });
  afterEach(() => cleanup());

  it("shows the empty state with suggested questions and focuses the input", async () => {
    render(<ChatDrawer open onClose={() => {}} />);
    expect(screen.getByRole("heading", { name: "Ask about today" })).toBeInTheDocument();
    const chips = within(screen.getByRole("group", { name: "Suggested questions" })).getAllByRole("button");
    expect(chips.map((c) => c.textContent)).toEqual([
      "Who needs me today?",
      "Why was Cedar suppressed?",
      "What's due before Friday?",
    ]);
    await waitFor(() => expect(screen.getByLabelText("Your question")).toHaveFocus());
  });

  it("asks a question and renders the director bubble, answer, evidence and Open button", async () => {
    let resolve!: (v: unknown) => void;
    chat.mockReturnValue(new Promise((r) => (resolve = r)));
    render(<ChatDrawer open onClose={() => {}} />);

    ask("What did Juniper ask for?");
    expect(chat).toHaveBeenCalledWith("What did Juniper ask for?");
    expect(screen.getByText("What did Juniper ask for?")).toHaveClass("chat-bubble-me");
    expect(screen.getByRole("log")).toHaveAttribute("aria-busy", "true");
    expect(screen.getByRole("button", { name: "Ask" })).toBeDisabled();
    expect(screen.getByText(/Checking today's queue/)).toBeInTheDocument();

    resolve({
      ok: true,
      status: 200,
      data: {
        answer: "Juniper asked for the volunteer roster.",
        evidence: [{ quote: "Can you send the roster?", date: "2026-12-14", source_id: "PN14", from_role: "partner" }],
        relationship_id: "rel-juniper",
      },
    });

    expect(await screen.findByText("Juniper asked for the volunteer roster.")).toBeInTheDocument();
    expect(screen.getByText("Can you send the roster?")).toBeInTheDocument();
    expect(screen.getByText(/source PN14/)).toBeInTheDocument();
    expect(screen.getByRole("log")).toHaveAttribute("aria-busy", "false");
    expect(screen.queryByText(/Checking today's queue/)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Open Juniper Ortiz/ }));
    expect(select).toHaveBeenCalledWith("rel-juniper");
  });

  it("shows an error bubble when the server fails", async () => {
    chat.mockResolvedValue({ ok: false, status: 500, data: { error: "boom" } });
    render(<ChatDrawer open onClose={() => {}} />);
    ask("Who needs me today?");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("I couldn't answer that just now. The server answered 500.");
    expect(screen.getByRole("button", { name: "Ask" })).not.toBeDisabled();
  });

  it("renders HTML in a question as plain text", async () => {
    chat.mockResolvedValue({ ok: true, status: 200, data: { answer: "<b>bold</b>", evidence: [] } });
    const { container } = render(<ChatDrawer open onClose={() => {}} />);
    ask('<img src=x onerror="alert(1)">');
    expect(screen.getByText('<img src=x onerror="alert(1)">')).toBeInTheDocument();
    expect(await screen.findByText("<b>bold</b>")).toBeInTheDocument();
    expect(container.querySelector("img")).toBeNull();
    expect(container.querySelector(".chat-log b")).toBeNull();
  });

  it("calls onClose on Escape and from the close button", () => {
    const onClose = vi.fn();
    render(<ChatDrawer open onClose={onClose} />);
    fireEvent.keyDown(screen.getByLabelText("Your question"), { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole("button", { name: "Close chat" }));
    expect(onClose).toHaveBeenCalledTimes(2);
  });

  it("is hidden and inert when closed", () => {
    const { container } = render(<ChatDrawer open={false} onClose={() => {}} />);
    const drawer = container.querySelector(".chat-drawer")!;
    expect(drawer).toHaveAttribute("hidden");
    expect(drawer).toHaveAttribute("inert");
  });
});

describe("answer source label", () => {
  it("says whether Claude or the built-in rules answered", () => {
    expect(answerSource("claude")).toBe("Answered by Claude from today's evidence");
    expect(answerSource("rules")).toBe("Built-in answer");
    expect(answerSource("rules", "ValueError")).toBe("Built-in answer (Claude couldn't answer this time)");
    expect(answerSource(undefined)).toBeUndefined();
  });
});
