import { useState } from "react";
import { ExternalLink, FileText, BookOpen, Newspaper, ChevronDown } from "lucide-react";
import type { Source } from "../../types/research";

const TYPE_ICON: Record<Source["type"], typeof FileText> = {
  paper: FileText,
  documentation: BookOpen,
  article: Newspaper,
  blog: Newspaper,
};

const TYPE_LABEL: Record<Source["type"], string> = {
  paper: "Research Paper",
  documentation: "Documentation",
  article: "Research Article",
  blog: "Blog Post",
};

export function SourceCard({ source, citationIndex }: { source: Source; citationIndex?: number }) {
  const [open, setOpen] = useState(false);
  const Icon = TYPE_ICON[source.type];

  return (
    <div className="rounded-xl border border-border bg-card overflow-hidden">
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-start gap-3 p-3.5 text-left hover:bg-card-elevated transition-colors"
        aria-expanded={open}
      >
        <div className="h-8 w-8 rounded-lg bg-card-elevated border border-border flex items-center justify-center text-text-secondary shrink-0">
          <Icon size={14} strokeWidth={1.75} />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-1.5 mb-0.5">
            {citationIndex !== undefined && (
              <span className="text-[10px] font-semibold text-accent bg-accent/15 rounded px-1.5 py-0.5">
                [{citationIndex}]
              </span>
            )}
            <p className="text-[11px] text-text-muted">{TYPE_LABEL[source.type]}</p>
          </div>
          <p className="text-[13.5px] font-medium text-text-primary leading-snug truncate">{source.title}</p>
          <div className="flex items-center gap-2 mt-1">
            <span className="text-[11.5px] text-text-secondary">{source.domain}</span>
            {source.publishedDate && <span className="text-[11px] text-text-muted">· {source.publishedDate}</span>}
            <span className="text-[11px] text-status-done ml-auto shrink-0">Relevance: {source.relevance}%</span>
          </div>
        </div>
        <ChevronDown size={14} className={`text-text-muted shrink-0 mt-1 transition-transform ${open ? "rotate-180" : ""}`} />
      </button>

      {open && (
        <div className="px-3.5 pb-3.5 pt-0 pl-[52px]">
          {source.excerpt && (
            <p className="text-[12.5px] text-text-secondary leading-relaxed border-l-2 border-border pl-3 mb-2.5">
              "{source.excerpt}"
            </p>
          )}
          <a
            href={source.url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 text-[12px] text-accent hover:text-accent-hover transition-colors"
          >
            View source <ExternalLink size={12} />
          </a>
        </div>
      )}
    </div>
  );
}
