import { useEffect, useRef, useState } from "react";
import type { Routing } from "./types";
import { CheckCircle2 } from "lucide-react";
import { useDashboard } from "./lib/store";
import { TopBar } from "./components/TopBar";
import { Overview } from "./components/Overview";
import { QueueList } from "./components/QueueList";
import { DetailPane } from "./components/DetailPane";
import { ChatDrawer } from "./components/ChatDrawer";
import { AllRelationships } from "./components/AllRelationships";
import { EmptyState, OfflineState, LoadingState } from "./components/States";

export function App() {
  const { loading, payload, decisions, selectedId, find, select, toastMessage } = useDashboard();
  const [view, setView] = useState<"today" | "all">("today");
  const [chatOpen, setChatOpen] = useState(false);
  const [tab, setTab] = useState<Routing>("ready_for_review");
  const selectedRouting = selectedId ? find(selectedId)?.routing : undefined;

  // Opening a relationship from anywhere (chat, a link, the back button) shows its pile.
  useEffect(() => {
    if (selectedRouting) setTab(selectedRouting);
  }, [selectedId, selectedRouting]);
  const chatToggle = useRef<HTMLButtonElement>(null);
  const offline = !loading && (payload?.error || payload?.mock_api_reachable === false);

  const closeChat = () => {
    setChatOpen(false);
    chatToggle.current?.focus();
  };

  let body;
  if (loading) body = <LoadingState />;
  else if (offline) body = <OfflineState detail={payload?.error} />;
  else if (!decisions.length) body = <EmptyState />;
  else if (view === "all")
    body = (
      <AllRelationships
        onOpen={(id) => {
          select(id);
          setView("today");
        }}
      />
    );
  else
    body = (
      <div className={`workspace ${selectedId ? "has-selection" : ""}`}>
        <div className="workspace-list">
          <Overview onShow={setTab} />
          <QueueList tab={tab} onTab={setTab} />
        </div>
        <div className="workspace-detail">
          <DetailPane />
        </div>
      </div>
    );

  return (
    <div className="app">
      <a className="skip-link" href="#main">
        Skip to the queue
      </a>
      <TopBar chatOpen={chatOpen} onToggleChat={() => setChatOpen((o) => !o)} chatToggleRef={chatToggle} />
      <main id="main" tabIndex={-1} className="app-main">
        {!loading && !offline && decisions.length > 0 && (
          <div className="view-switch" role="group" aria-label="View">
            <button type="button" className={`chip ${view === "today" ? "is-on" : ""}`} aria-pressed={view === "today"} onClick={() => setView("today")}>
              Today
            </button>
            <button type="button" className={`chip ${view === "all" ? "is-on" : ""}`} aria-pressed={view === "all"} onClick={() => setView("all")}>
              All relationships
            </button>
          </div>
        )}
        {body}
      </main>
      <ChatDrawer open={chatOpen} onClose={closeChat} />
      {toastMessage && (
        <div className="toast" role="status" aria-live="polite">
          <CheckCircle2 aria-hidden="true" />
          {toastMessage}
        </div>
      )}
    </div>
  );
}
