import { LandingView } from "../components/research/LandingView";
import { ActiveResearchView } from "../components/research/ActiveResearchView";
import { ResearchReport } from "../components/report/ResearchReport";
import { ErrorState } from "../components/common/States";
import type { ResearchRunState } from "../types/research";

interface WorkspaceProps {
  state: ResearchRunState;
  onStart: (query: string) => void;
  onRetry: () => void;
}

export function Workspace({ state, onStart, onRetry }: WorkspaceProps) {
  if (state.status === "idle") {
    return (
      <div className="flex-1 overflow-y-auto scrollbar-thin">
        <LandingView onStart={onStart} />
      </div>
    );
  }

  if (state.status === "error") {
    return (
      <div className="flex-1 overflow-y-auto scrollbar-thin flex items-center justify-center">
        <ErrorState message={state.errorMessage} onRetry={onRetry} />
      </div>
    );
  }

  if (state.status === "running") {
    return (
      <div className="flex-1 overflow-y-auto scrollbar-thin">
        <ActiveResearchView query={state.query} agents={state.agents} progressPercent={state.progressPercent} />
      </div>
    );
  }

  // completed
  return (
    <div className="flex-1 overflow-y-auto scrollbar-thin">
      <div className="max-w-2xl mx-auto w-full py-10 px-6">
        <p className="text-[11px] font-medium uppercase tracking-wide text-text-muted mb-1">Research complete</p>
        <h2 className="text-[19px] font-semibold text-text-primary mb-6 leading-snug">"{state.query}"</h2>
        {state.report && (
          <ResearchReport report={state.report} sources={state.sources} agentCount={state.agents.length} />
        )}
      </div>
    </div>
  );
}
