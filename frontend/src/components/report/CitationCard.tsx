import { useState, useRef, useEffect } from "react";
import { ExternalLink } from "lucide-react";
import type { Source } from "../../types/research";

export function CitationBadge({ index, source }: { index: number; source?: Source }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  return (
    <span className="relative inline-block" ref={ref}>
      <button
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-label={`Citation ${index}${source ? `: ${source.title}` : ""}`}
        className="inline-flex items-center justify-center align-super text-[10px] font-semibold text-accent bg-accent/15 hover:bg-accent/25 rounded px-1 py-0.5 mx-0.5 transition-colors"
      >
        {index}
      </button>
      {open && source && (
        <div className="absolute z-20 bottom-full left-1/2 -translate-x-1/2 mb-2 w-64 rounded-lg border border-border bg-card-elevated shadow-xl p-3">
          <p className="text-[12.5px] font-medium text-text-primary leading-snug mb-1">{source.title}</p>
          <p className="text-[11px] text-text-muted mb-1.5">{source.domain}</p>
          {source.excerpt && <p className="text-[11.5px] text-text-secondary leading-relaxed mb-2">"{source.excerpt}"</p>}
          <a
            href={source.url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 text-[11.5px] text-accent hover:text-accent-hover transition-colors"
          >
            Open source <ExternalLink size={11} />
          </a>
        </div>
      )}
    </span>
  );
}
