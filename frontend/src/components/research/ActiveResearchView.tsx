import type { AgentState } from "../../types/research";
import { ResearchProgress } from "./ResearchProgress";
import { AgentTimeline } from "../agents/AgentTimeline";

export function ActiveResearchView({
  query,
  agents,
  progressPercent,
}: {
  query: string;
  agents: AgentState[];
  progressPercent: number;
}) {
  const completedCount = agents.filter((a) => a.status === "completed").length;

  return (
    <div className="max-w-2xl mx-auto w-full py-10 px-6">
      <p className="text-[11px] font-medium uppercase tracking-wide text-text-muted mb-1">Researching</p>
      <h2 className="text-[19px] font-semibold text-text-primary mb-6 leading-snug">"{query}"</h2>

      <div className="mb-8">
        <ResearchProgress percent={progressPercent} completedCount={completedCount} totalCount={agents.length} />
      </div>

      <AgentTimeline agents={agents} query={query} />
    </div>
  );
}
