import type { AgentStatus } from "../../types/research";

const STATUS_STYLES: Record<AgentStatus, { dot: string; label: string; text: string }> = {
  idle: { dot: "bg-status-idle", label: "Idle", text: "text-text-muted" },
  waiting: { dot: "bg-status-waiting", label: "Waiting", text: "text-status-waiting" },
  working: { dot: "bg-status-working animate-pulse", label: "Working", text: "text-status-working" },
  completed: { dot: "bg-status-done", label: "Completed", text: "text-status-done" },
  error: { dot: "bg-status-error", label: "Error", text: "text-status-error" },
};

export function StatusIndicator({
  status,
  label,
  showLabel = true,
}: {
  status: AgentStatus;
  label?: string;
  showLabel?: boolean;
}) {
  const style = STATUS_STYLES[status];
  return (
    <span className="inline-flex items-center gap-1.5" role="status" aria-label={label ?? style.label}>
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} aria-hidden="true" />
      {showLabel && <span className={`text-xs font-medium ${style.text}`}>{label ?? style.label}</span>}
    </span>
  );
}
