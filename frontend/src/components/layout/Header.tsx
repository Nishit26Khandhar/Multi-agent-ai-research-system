import { Search, Bell, Sun } from "lucide-react";

export function Header({ title, systemOnline = true }: { title: string; systemOnline?: boolean }) {
  return (
    <header className="h-16 shrink-0 border-b border-border flex items-center justify-between px-6 bg-bg">
      <div className="flex items-center gap-3 min-w-0">
        <h1 className="text-[15px] font-semibold text-text-primary truncate">{title}</h1>
        <span className="hidden sm:flex items-center gap-1.5 text-[12px] text-text-muted">
          <span className={`h-1.5 w-1.5 rounded-full ${systemOnline ? "bg-status-done" : "bg-status-error"}`} />
          System {systemOnline ? "Online" : "Offline"}
        </span>
      </div>
      <div className="flex items-center gap-1">
        <button className="h-8 w-8 rounded-lg flex items-center justify-center text-text-muted hover:bg-card-elevated hover:text-text-primary transition-colors" aria-label="Search">
          <Search size={16} />
        </button>
        <button className="h-8 w-8 rounded-lg flex items-center justify-center text-text-muted hover:bg-card-elevated hover:text-text-primary transition-colors" aria-label="Toggle theme">
          <Sun size={16} />
        </button>
        <button className="h-8 w-8 rounded-lg flex items-center justify-center text-text-muted hover:bg-card-elevated hover:text-text-primary transition-colors" aria-label="Notifications">
          <Bell size={16} />
        </button>
        <div className="h-7 w-7 ml-1 rounded-full bg-card-elevated border border-border flex items-center justify-center text-[11px] font-semibold text-text-secondary">
          N
        </div>
      </div>
    </header>
  );
}
