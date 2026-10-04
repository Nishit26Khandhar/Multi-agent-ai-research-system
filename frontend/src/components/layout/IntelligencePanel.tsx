import { useState } from "react";
import { PanelRightClose, PanelRightOpen } from "lucide-react";
import type { AgentState, ActivityEvent, Source } from "../../types/research";
import { AgentCard } from "../agents/AgentCard";
import { SearchResultCard } from "../sources/SearchResultCard";
import { EmptyState } from "../common/States";
import { Activity as ActivityIcon } from "lucide-react";

type Tab = "agents" | "sources" | "activity";

interface IntelligencePanelProps {
  agents: AgentState[];
  sources: Source[];
  activity: ActivityEvent[];
  collapsed: boolean;
  onToggleCollapse: () => void;
}

export function IntelligencePanel({ agents, sources, activity, collapsed, onToggleCollapse }: IntelligencePanelProps) {
  const [tab, setTab] = useState<Tab>("agents");

  if (collapsed) {
    return (
      <div className="hidden lg:flex flex-col items-center w-12 shrink-0 border-l border-border bg-bg-secondary py-4">
        <button
          onClick={onToggleCollapse}
          className="h-8 w-8 rounded-lg flex items-center justify-center text-text-muted hover:bg-card-elevated hover:text-text-primary transition-colors"
          aria-label="Expand research intelligence panel"
        >
          <PanelRightOpen size={16} />
        </button>
      </div>
    );
  }

  return (
    <aside className="hidden lg:flex flex-col w-[320px] shrink-0 border-l border-border bg-bg-secondary">
      <div className="flex items-center justify-between px-4 h-14 border-b border-border shrink-0">
        <p className="text-[13px] font-semibold text-text-primary">Research Intelligence</p>
        <button
          onClick={onToggleCollapse}
          className="h-7 w-7 rounded-md flex items-center justify-center text-text-muted hover:bg-card-elevated hover:text-text-primary transition-colors"
          aria-label="Collapse panel"
        >
          <PanelRightClose size={15} />
        </button>
      </div>

      <div className="flex border-b border-border shrink-0 px-2 pt-2 gap-1">
        {(["agents", "sources", "activity"] as Tab[]).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`flex-1 text-[12.5px] font-medium capitalize pb-2.5 border-b-2 transition-colors ${
              tab === t ? "border-accent text-text-primary" : "border-transparent text-text-muted hover:text-text-secondary"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto scrollbar-thin p-3">
        {tab === "agents" && (
          <div className="space-y-2">
            {agents.map((a) => (
              <AgentCard key={a.key} agent={a} />
            ))}
          </div>
        )}

        {tab === "sources" && (
          <div>
            {sources.length === 0 ? (
              <EmptyState
                title="No sources yet"
                description="Sources will appear here once the Search agent begins retrieving evidence."
              />
            ) : (
              <div className="space-y-0.5">
                {sources.map((s) => (
                  <SearchResultCard key={s.id} source={s} />
                ))}
              </div>
            )}
          </div>
        )}

        {tab === "activity" && (
          <div>
            {activity.length === 0 ? (
              <EmptyState icon={<ActivityIcon size={20} />} title="No activity yet" description="System events will stream here as agents run." />
            ) : (
              <ul className="space-y-3">
                {activity
                  .slice()
                  .reverse()
                  .map((e) => (
                    <li key={e.id} className="text-[12px]">
                      <span className="text-text-muted tabular-nums">{e.timestamp}</span>
                      <p className="text-text-secondary leading-snug mt-0.5">{e.message}</p>
                    </li>
                  ))}
              </ul>
            )}
          </div>
        )}
      </div>
    </aside>
  );
}
