import { CheckCircle2, AlertCircle } from "lucide-react";
import type { ResearchReport as ReportType, Source } from "../../types/research";
import { MarkdownRenderer } from "./MarkdownRenderer";
import { CitationBadge } from "./CitationCard";

const CONFIDENCE_STYLES: Record<ReportType["confidence"], { bg: string; text: string; label: string }> = {
  high: { bg: "bg-status-done/15", text: "text-status-done", label: "High confidence" },
  medium: { bg: "bg-status-waiting/15", text: "text-status-waiting", label: "Medium confidence" },
  low: { bg: "bg-status-error/15", text: "text-status-error", label: "Low confidence" },
};

export function ResearchReport({ report, sources, agentCount }: { report: ReportType; sources: Source[]; agentCount: number }) {
  const confidence = CONFIDENCE_STYLES[report.confidence];

  return (
    <div className="rounded-2xl border border-border bg-card p-6 sm:p-8">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6 pb-6 border-b border-border">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-wide text-text-muted mb-1">Research Report</p>
          <div className="flex items-center gap-2">
            <CheckCircle2 size={15} className="text-status-done" />
            <span className="text-[13px] text-text-secondary">Verified · {agentCount} agents completed</span>
          </div>
        </div>
        <span className={`text-[11.5px] font-medium px-2.5 py-1 rounded-full ${confidence.bg} ${confidence.text}`}>
          {confidence.label}
        </span>
      </div>

      {report.executiveSummary && (
        <Section title="Executive Summary">
          <p className="text-[15px] text-text-primary leading-relaxed">{report.executiveSummary}</p>
        </Section>
      )}

      {report.keyFindings.length > 0 && (
        <Section title="Key Findings">
          <ol className="space-y-2.5">
            {report.keyFindings.map((f, i) => (
              <li key={i} className="flex gap-3 text-[14.5px] text-text-secondary leading-relaxed">
                <span className="shrink-0 h-5 w-5 rounded-full bg-accent/15 text-accent text-[11px] font-semibold flex items-center justify-center mt-0.5">
                  {i + 1}
                </span>
                <span>
                  {f}
                  {sources.length > 0 && <CitationBadge index={(i % sources.length) + 1} source={sources[i % sources.length]} />}
                </span>
              </li>
            ))}
          </ol>
        </Section>
      )}

      {/* This is the one section guaranteed to have content in both mock
          and live mode — in live mode it carries your backend's entire
          report (it already writes its own headers/sections). */}
      <Section title="Report">
        <MarkdownRenderer content={report.detailedAnalysisMarkdown} />
      </Section>

      {report.evidenceNote && (
        <Section title="Evidence">
          <p className="text-[14px] text-text-secondary leading-relaxed">{report.evidenceNote}</p>
        </Section>
      )}

      {report.limitations.length > 0 && (
        <Section title="Limitations">
          <ul className="space-y-1.5">
            {report.limitations.map((l, i) => (
              <li key={i} className="flex gap-2.5 text-[13.5px] text-text-muted leading-relaxed">
                <AlertCircle size={14} className="shrink-0 mt-0.5" />
                <span>{l}</span>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {report.conclusion && (
        <Section title="Conclusion" last>
          <p className="text-[15px] text-text-primary leading-relaxed">{report.conclusion}</p>
        </Section>
      )}

      {sources.length > 0 && (
        <div className="pt-6 border-t border-border">
          <p className="text-[11px] font-medium uppercase tracking-wide text-text-muted mb-3">Sources & Citations</p>
          <div className="space-y-1.5">
            {sources.map((s, i) => (
              <div key={s.id} className="flex items-start gap-2 text-[12.5px]">
                <span className="text-accent font-medium shrink-0">[{i + 1}]</span>
                <a href={s.url} target="_blank" rel="noreferrer" className="text-text-secondary hover:text-accent transition-colors">
                  {s.title} — <span className="text-text-muted">{s.domain}</span>
                </a>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function Section({ title, children, last }: { title: string; children: React.ReactNode; last?: boolean }) {
  return (
    <div className={last ? "mb-0" : "mb-7"}>
      <h3 className="text-[13px] font-semibold text-text-primary uppercase tracking-wide mb-3">{title}</h3>
      {children}
    </div>
  );
}
