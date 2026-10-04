import { Check, X, Loader2, Circle } from "lucide-react";
import type { AgentState } from "../../types/research";
import { AGENT_ICONS } from "./agentIcons";

export function AgentCard({ agent }: { agent: AgentState }) {
  const Icon = AGENT_ICONS[agent.key];

  const statusIcon = {
    idle: <Circle size={13} className="text-status-idle" />,
    waiting: <Circle size={13} className="text-status-waiting" />,
    working: <Loader2 size={13} className="text-status-working animate-spin" />,
    completed: <Check size={13} className="text-status-done" />,
    error: <X size={13} className="text-status-error" />,
  }[agent.status];

  const isActive = agent.status === "working";

  return (
    <div
      className={`rounded-xl border p-3.5 transition-colors ${
        isActive
          ? "border-accent/40 bg-accent/5"
          : agent.status === "completed"
          ? "border-border bg-card"
          : "border-border bg-card/60"
      }`}
    >
      <div className="flex items-start gap-3">
        <div
          className={`h-8 w-8 rounded-lg flex items-center justify-center shrink-0 ${
            agent.status === "idle" || agent.status === "waiting"
              ? "bg-card-elevated text-text-muted"
              : "bg-accent/15 text-accent"
          }`}
        >
          <Icon size={15} strokeWidth={1.75} />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center justify-between gap-2">
            <p className="text-[13px] font-medium text-text-primary truncate">{agent.name}</p>
            {statusIcon}
          </div>
          <p className="text-[12px] text-text-secondary truncate mt-0.5">
            {agent.status === "working" && agent.task}
            {agent.status === "completed" && (agent.task ?? "Completed")}
            {agent.status === "waiting" && "Waiting"}
            {agent.status === "idle" && agent.description}
            {agent.status === "error" && "Failed"}
          </p>
        </div>
      </div>
      {agent.durationSeconds !== undefined && agent.status === "completed" && (
        <p className="text-[11px] text-text-muted mt-2 pl-11">{agent.durationSeconds}s</p>
      )}
    </div>
  );
}
