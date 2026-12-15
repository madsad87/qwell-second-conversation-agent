import { useEffect, useRef, useState } from "react";
import type { Routing } from "./types";
import { CheckCircle2 } from "lucide-react";
import { useDashboard } from "./lib/store";
import { TopBar } from "./components/TopBar";
import { Overview } from "./components/Overview";
import { QueueList } from "./components/QueueList";
import { DetailPane } from "./components/DetailPane";
import { ChatDrawer } from "./components/ChatDrawer";
import { EmptyState, OfflineState, LoadingState } from "./components/States";

export function App() {
  const { loading, payload, decisions, selectedId, find, toastMessage } = useDashboard();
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
