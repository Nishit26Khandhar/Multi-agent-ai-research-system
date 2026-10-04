import { Check, Loader2, User, CornerDownLeft } from "lucide-react";
import type { AgentState } from "../../types/research";
import { AGENT_ICONS } from "./agentIcons";

export function AgentTimeline({ agents, query }: { agents: AgentState[]; query: string }) {
  return (
    <div className="relative pl-1">
      {/* User query node */}
      <FlowNode
        icon={<User size={14} />}
        label="User Query"
        sublabel={query}
        status="completed"
        isFirst
      />

      {agents.map((agent, i) => {
        const Icon = AGENT_ICONS[agent.key];
        const isLast = i === agents.length - 1;
        return (
          <div key={agent.key} className="relative">
            <FlowNode
              icon={<Icon size={14} />}
              label={agent.name}
              sublabel={
                agent.status === "working"
                  ? agent.task
                  : agent.status === "completed"
                  ? agent.task ?? "Completed"
                  : agent.status === "error"
                  ? "Failed"
                  : "Waiting"
              }
              status={agent.status}
              isLast={isLast}
            />
            {agent.key === "verification" && (
              <div className="ml-14 mb-3 -mt-1 flex items-center gap-2 text-[11px] text-text-muted border border-dashed border-border rounded-lg px-2.5 py-1.5 w-fit">
                <CornerDownLeft size={12} className="text-status-waiting" />
                <span>If confidence is low, routes back to Search for additional evidence</span>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

function FlowNode({
  icon,
  label,
  sublabel,
  status,
  isFirst,
  isLast,
}: {
  icon: React.ReactNode;
  label: string;
  sublabel?: string;
  status: AgentState["status"] | "completed";
  isFirst?: boolean;
  isLast?: boolean;
}) {
  const dotColor =
    status === "working"
      ? "bg-accent/15 border-accent text-accent"
      : status === "completed"
      ? "bg-status-done/15 border-status-done text-status-done"
      : status === "error"
      ? "bg-status-error/15 border-status-error text-status-error"
      : "bg-card-elevated border-border text-text-muted";

  return (
    <div className="flex gap-3">
      <div className="flex flex-col items-center">
        <div className={`h-9 w-9 rounded-full border flex items-center justify-center shrink-0 transition-colors ${dotColor}`}>
          {status === "working" ? <Loader2 size={14} className="animate-spin" /> : status === "completed" ? <Check size={14} /> : icon}
        </div>
        {!isLast && <div className="w-px flex-1 bg-border my-1 min-h-[18px]" />}
      </div>
      <div className={`pb-5 ${isFirst ? "pt-0.5" : "pt-1"} min-w-0`}>
        <p className="text-[13.5px] font-medium text-text-primary">{label}</p>
        {sublabel && <p className="text-[12px] text-text-secondary truncate max-w-md mt-0.5">{sublabel}</p>}
      </div>
    </div>
  );
}
