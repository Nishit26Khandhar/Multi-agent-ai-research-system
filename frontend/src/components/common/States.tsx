import { Network, Loader2, AlertTriangle } from "lucide-react";
import type { ReactNode } from "react";

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-16 px-6">
      <div className="h-12 w-12 rounded-xl bg-card-elevated border border-border flex items-center justify-center text-text-secondary mb-5">
        {icon ?? <Network size={22} strokeWidth={1.75} />}
      </div>
      <h3 className="text-base font-semibold text-text-primary mb-2">{title}</h3>
      <p className="text-sm text-text-secondary max-w-sm leading-relaxed mb-6">{description}</p>
      {action}
    </div>
  );
}

export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2.5 text-text-secondary text-sm py-8 justify-center">
      <Loader2 size={16} className="animate-spin" />
      <span>{label}</span>
    </div>
  );
}

export function SkeletonLine({ width = "100%" }: { width?: string }) {
  return <div className="h-3 rounded bg-card-elevated animate-pulse" style={{ width }} />;
}

export function SkeletonCard() {
  return (
    <div className="rounded-xl border border-border bg-card p-4 space-y-3">
      <SkeletonLine width="40%" />
      <SkeletonLine width="90%" />
      <SkeletonLine width="70%" />
    </div>
  );
}

export function ErrorState({
  title = "Research interrupted",
  message = "An agent was unable to complete its task.",
  onRetry,
}: {
  title?: string;
  message?: string;
  onRetry?: () => void;
}) {
  return (
    <div className="flex flex-col items-center text-center py-16 px-6">
      <div className="h-12 w-12 rounded-xl bg-status-error/10 border border-status-error/30 flex items-center justify-center text-status-error mb-5">
        <AlertTriangle size={22} strokeWidth={1.75} />
      </div>
      <h3 className="text-base font-semibold text-text-primary mb-2">{title}</h3>
      <p className="text-sm text-text-secondary max-w-sm leading-relaxed mb-6">{message}</p>
      <div className="flex gap-3">
        {onRetry && (
          <button
            onClick={onRetry}
            className="px-4 py-2 rounded-lg bg-accent hover:bg-accent-hover text-white text-sm font-medium transition-colors"
          >
            Retry research
          </button>
        )}
        <button className="px-4 py-2 rounded-lg border border-border hover:border-border-hover text-text-secondary text-sm font-medium transition-colors">
          View details
        </button>
      </div>
    </div>
  );
}
