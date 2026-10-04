import { ResearchInput } from "./ResearchInput";
import { EXAMPLE_QUERIES } from "../../data/mockData";
import { ArrowUpRight } from "lucide-react";

export function LandingView({ onStart }: { onStart: (query: string) => void }) {
  return (
    <div className="max-w-2xl mx-auto w-full py-16 px-6">
      <div className="text-center mb-8">
        <h2 className="text-[28px] sm:text-[32px] font-bold text-text-primary tracking-tight mb-3">
          What would you like me to research?
        </h2>
        <p className="text-[15px] text-text-secondary max-w-lg mx-auto leading-relaxed">
          Ask a complex question and let multiple AI agents research, analyze, verify, and synthesize the answer.
        </p>
      </div>

      <ResearchInput onSubmit={onStart} />

      <div className="mt-8">
        <p className="text-[11px] font-medium uppercase tracking-wide text-text-muted mb-3">Try an example</p>
        <div className="grid sm:grid-cols-2 gap-3">
          {EXAMPLE_QUERIES.map((q) => (
            <button
              key={q}
              onClick={() => onStart(q)}
              className="group text-left rounded-xl border border-border bg-card hover:border-border-hover hover:bg-card-elevated transition-colors p-4"
            >
              <div className="flex items-start justify-between gap-2">
                <p className="text-[13.5px] text-text-secondary group-hover:text-text-primary leading-snug transition-colors">
                  {q}
                </p>
                <ArrowUpRight size={14} className="text-text-muted group-hover:text-accent shrink-0 mt-0.5 transition-colors" />
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
