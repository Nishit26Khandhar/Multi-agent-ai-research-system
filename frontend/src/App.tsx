import { useState } from "react";
import { Sidebar } from "./components/layout/Sidebar";
import { Header } from "./components/layout/Header";
import { IntelligencePanel } from "./components/layout/IntelligencePanel";
import { SettingsPanel } from "./components/common/SettingsPanel";
import { Workspace } from "./pages/Workspace";
import { useResearch } from "./hooks/useResearch";
import { MOCK_SESSIONS, RECENT_QUERIES } from "./data/mockData";

function App() {
  const { state, run, reset } = useResearch();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [panelCollapsed, setPanelCollapsed] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);

  const headerTitle = state.status === "idle" ? "AI Research Workspace" : "AI Research Workspace";

  return (
    <div className="flex h-screen w-full bg-bg overflow-hidden">
      <Sidebar
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((v) => !v)}
        sessions={MOCK_SESSIONS}
        onNewResearch={reset}
        onSelectExample={run}
        onOpenSettings={() => setSettingsOpen(true)}
        recentQueries={RECENT_QUERIES}
      />

      <div className="flex flex-col flex-1 min-w-0">
        <Header title={headerTitle} systemOnline />
        <div className="flex flex-1 min-h-0">
          <Workspace state={state} onStart={run} onRetry={reset} />
          <IntelligencePanel
            agents={state.agents}
            sources={state.sources}
            activity={state.activity}
            collapsed={panelCollapsed}
            onToggleCollapse={() => setPanelCollapsed((v) => !v)}
          />
        </div>
      </div>

      <SettingsPanel open={settingsOpen} onClose={() => setSettingsOpen(false)} />
    </div>
  );
}

export default App;
