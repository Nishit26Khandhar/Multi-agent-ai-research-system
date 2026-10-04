import { Plus, History, Settings as SettingsIcon, BookOpen, GitFork, Network, PanelLeftClose, PanelLeftOpen } from "lucide-react";
import type { ResearchSession } from "../../types/research";
import { StatusIndicator } from "../common/StatusIndicator";

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
  sessions: ResearchSession[];
  onNewResearch: () => void;
  onSelectExample: (query: string) => void;
  onOpenSettings: () => void;
  recentQueries: string[];
}

export function Sidebar({
  collapsed,
  onToggleCollapse,
  sessions,
  onNewResearch,
  onSelectExample,
  onOpenSettings,
  recentQueries,
}: SidebarProps) {
  if (collapsed) {
    return (
      <aside className="hidden md:flex flex-col items-center w-[64px] shrink-0 bg-bg-secondary border-r border-border py-4 gap-4">
        <button
          onClick={onToggleCollapse}
          className="h-9 w-9 rounded-lg flex items-center justify-center text-text-secondary hover:bg-card-elevated hover:text-text-primary transition-colors"
          aria-label="Expand sidebar"
        >
          <PanelLeftOpen size={18} />
        </button>
        <button
          onClick={onNewResearch}
          className="h-9 w-9 rounded-lg flex items-center justify-center bg-accent hover:bg-accent-hover text-white transition-colors"
          aria-label="New research"
        >
          <Plus size={18} />
        </button>
      </aside>
    );
  }

  return (
    <aside className="hidden md:flex flex-col w-[260px] shrink-0 bg-bg-secondary border-r border-border">
      {/* Logo */}
      <div className="flex items-center justify-between px-4 h-16 border-b border-border">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="h-7 w-7 rounded-md bg-accent/15 border border-accent/30 flex items-center justify-center shrink-0">
            <Network size={15} className="text-accent" strokeWidth={2} />
          </div>
          <div className="min-w-0">
            <p className="text-sm font-semibold text-text-primary leading-tight truncate">ResearchAI</p>
            <p className="text-[11px] text-text-muted leading-tight truncate">Multi-Agent Research System</p>
          </div>
        </div>
        <button
          onClick={onToggleCollapse}
          className="h-7 w-7 rounded-md flex items-center justify-center text-text-muted hover:bg-card-elevated hover:text-text-primary transition-colors shrink-0"
          aria-label="Collapse sidebar"
        >
          <PanelLeftClose size={15} />
        </button>
      </div>

      <div className="p-3">
        <button
          onClick={onNewResearch}
          className="w-full flex items-center justify-center gap-2 rounded-lg bg-accent hover:bg-accent-hover text-white text-sm font-medium py-2.5 transition-colors"
        >
          <Plus size={16} />
          New Research
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto scrollbar-thin px-3 pb-3 space-y-6">
        <div>
          <p className="px-1 pb-2 text-[11px] font-medium uppercase tracking-wide text-text-muted">Recent Research</p>
          <ul className="space-y-0.5">
            {recentQueries.map((q) => (
              <li key={q}>
                <button
                  onClick={() => onSelectExample(q)}
                  className="w-full text-left text-[13px] text-text-secondary hover:text-text-primary hover:bg-card-elevated rounded-md px-2 py-1.5 truncate transition-colors"
                  title={q}
                >
                  {q}
                </button>
              </li>
            ))}
          </ul>
        </div>

        <div>
          <p className="px-1 pb-2 text-[11px] font-medium uppercase tracking-wide text-text-muted flex items-center gap-1.5">
            <History size={12} /> Sessions
          </p>
          <ul className="space-y-1">
            {sessions.map((s) => (
              <li key={s.id} className="rounded-md px-2 py-1.5 hover:bg-card-elevated transition-colors cursor-pointer">
                <p className="text-[13px] text-text-secondary truncate">{s.query}</p>
                <div className="flex items-center gap-2 mt-0.5">
                  <StatusIndicator
                    status={s.status === "completed" ? "completed" : s.status === "error" ? "error" : "working"}
                    label={s.status === "completed" ? "Completed" : s.status === "error" ? "Failed" : "In progress"}
                  />
                  <span className="text-[11px] text-text-muted">· {s.sourceCount} sources</span>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </nav>

      <div className="border-t border-border p-3 space-y-0.5">
        <button
          onClick={onOpenSettings}
          className="w-full flex items-center gap-2.5 text-[13px] text-text-secondary hover:text-text-primary hover:bg-card-elevated rounded-md px-2 py-1.5 transition-colors"
        >
          <SettingsIcon size={15} /> Settings
        </button>
        <a href="#" className="flex items-center gap-2.5 text-[13px] text-text-secondary hover:text-text-primary hover:bg-card-elevated rounded-md px-2 py-1.5 transition-colors">
          <BookOpen size={15} /> Documentation
        </a>
        <a href="#" className="flex items-center gap-2.5 text-[13px] text-text-secondary hover:text-text-primary hover:bg-card-elevated rounded-md px-2 py-1.5 transition-colors">
          <GitFork size={15} /> GitHub
        </a>
        <div className="flex items-center gap-2.5 px-2 pt-2 mt-1 border-t border-border">
          <div className="h-7 w-7 rounded-full bg-card-elevated border border-border flex items-center justify-center text-[11px] font-semibold text-text-secondary">
            N
          </div>
          <div className="min-w-0">
            <p className="text-[13px] text-text-primary truncate">Nishit</p>
            <p className="text-[11px] text-text-muted truncate">Free plan</p>
          </div>
        </div>
      </div>
    </aside>
  );
}
