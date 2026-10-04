import { ExternalLink } from "lucide-react";
import type { Source } from "../../types/research";

/** Compact one-line result, used in the right-panel Sources tab. */
export function SearchResultCard({ source }: { source: Source }) {
  return (
    <a
      href={source.url}
      target="_blank"
      rel="noreferrer"
      className="group flex items-center gap-2.5 rounded-lg px-2.5 py-2 hover:bg-card-elevated transition-colors"
    >
      <div className="h-1.5 w-1.5 rounded-full bg-status-done shrink-0" />
      <div className="min-w-0 flex-1">
        <p className="text-[12.5px] text-text-primary truncate group-hover:text-accent transition-colors">
          {source.title}
        </p>
        <p className="text-[11px] text-text-muted truncate">{source.domain}</p>
      </div>
      <span className="text-[10.5px] text-text-muted shrink-0">{source.relevance}%</span>
      <ExternalLink size={11} className="text-text-muted shrink-0" />
    </a>
  );
}
