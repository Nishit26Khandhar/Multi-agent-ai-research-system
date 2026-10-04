import { useState, type KeyboardEvent } from "react";
import { ArrowUp, Globe, Database, Sparkles, Quote } from "lucide-react";

interface ResearchInputProps {
  onSubmit: (query: string) => void;
  initialValue?: string;
  disabled?: boolean;
}

export function ResearchInput({ onSubmit, initialValue = "", disabled }: ResearchInputProps) {
  const [value, setValue] = useState(initialValue);

  const submit = () => {
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSubmit(trimmed);
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) submit();
  };

  return (
    <div className="w-full rounded-2xl border border-border bg-card focus-within:border-border-hover transition-colors">
      <textarea
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Ask anything you want to research..."
        rows={3}
        disabled={disabled}
        className="w-full resize-none bg-transparent px-5 pt-4 pb-2 text-[15px] text-text-primary placeholder:text-text-muted focus:outline-none"
      />
      <div className="flex items-center justify-between px-4 pb-3 pt-1">
        <div className="flex items-center gap-1.5 flex-wrap">
          <PillToggle icon={<Globe size={12} />} label="Web Search" defaultOn />
          <PillToggle icon={<Database size={12} />} label="Knowledge Base" defaultOn />
          <PillToggle icon={<Sparkles size={12} />} label="Deep Research" />
          <PillToggle icon={<Quote size={12} />} label="Citations" defaultOn />
        </div>
        <button
          onClick={submit}
          disabled={!value.trim() || disabled}
          className="flex items-center gap-1.5 rounded-lg bg-accent hover:bg-accent-hover disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-medium px-4 py-2 transition-colors shrink-0"
        >
          Start Research
          <ArrowUp size={14} />
        </button>
      </div>
    </div>
  );
}

function PillToggle({ icon, label, defaultOn = false }: { icon: React.ReactNode; label: string; defaultOn?: boolean }) {
  const [on, setOn] = useState(defaultOn);
  return (
    <button
      type="button"
      onClick={() => setOn((v) => !v)}
      aria-pressed={on}
      className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11.5px] font-medium transition-colors ${
        on
          ? "bg-accent/15 border-accent/40 text-accent"
          : "bg-transparent border-border text-text-muted hover:text-text-secondary"
      }`}
    >
      {icon}
      {label}
    </button>
  );
}
