import { X } from "lucide-react";
import { useEffect } from "react";

export function SettingsPanel({ open, onClose }: { open: boolean; onClose: () => void }) {
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    if (open) document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" role="dialog" aria-modal="true" aria-label="Settings">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className="relative w-full max-w-lg max-h-[85vh] overflow-y-auto scrollbar-thin rounded-2xl border border-border bg-card-elevated shadow-2xl">
        <div className="flex items-center justify-between px-5 h-14 border-b border-border sticky top-0 bg-card-elevated">
          <h2 className="text-[14px] font-semibold text-text-primary">Settings</h2>
          <button onClick={onClose} className="h-7 w-7 rounded-md flex items-center justify-center text-text-muted hover:bg-card hover:text-text-primary transition-colors" aria-label="Close settings">
            <X size={16} />
          </button>
        </div>

        <div className="p-5 space-y-7">
          <SettingsSection title="Model Configuration">
            <FieldSelect label="Provider" options={["OpenAI", "Gemini", "Anthropic", "Groq", "Ollama"]} defaultValue="Groq" />
            <FieldSelect label="Model" options={["GPT-4o", "Gemini 2.5 Flash", "Claude", "Llama 3.3 70B", "GPT-OSS-120B"]} defaultValue="GPT-OSS-120B" />
          </SettingsSection>

          <SettingsSection title="Research Settings">
            <FieldSelect label="Maximum research iterations" options={["1", "2", "3", "5"]} defaultValue="3" />
            <FieldSelect label="Number of sources" options={["5", "10", "15", "20"]} defaultValue="10" />
            <Toggle label="Enable web search" defaultOn />
            <Toggle label="Enable knowledge base" defaultOn />
            <Toggle label="Enable verification" defaultOn />
            <Toggle label="Enable citations" defaultOn />
          </SettingsSection>

          <SettingsSection title="System">
            <StatusRow label="API status" ok />
            <StatusRow label="Backend connection" ok={false} note="Not connected — using demo data" />
            <StatusRow label="Vector database" ok />
          </SettingsSection>
        </div>
      </div>
    </div>
  );
}

function SettingsSection({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <p className="text-[11px] font-medium uppercase tracking-wide text-text-muted mb-3">{title}</p>
      <div className="space-y-3">{children}</div>
    </div>
  );
}

function FieldSelect({ label, options, defaultValue }: { label: string; options: string[]; defaultValue?: string }) {
  return (
    <label className="block">
      <span className="block text-[12.5px] text-text-secondary mb-1.5">{label}</span>
      <select
        defaultValue={defaultValue}
        className="w-full rounded-lg border border-border bg-card text-text-primary text-[13px] px-3 py-2 focus:outline-none focus:border-border-hover"
      >
        {options.map((o) => (
          <option key={o}>{o}</option>
        ))}
      </select>
    </label>
  );
}

function Toggle({ label, defaultOn }: { label: string; defaultOn?: boolean }) {
  return (
    <label className="flex items-center justify-between cursor-pointer">
      <span className="text-[12.5px] text-text-secondary">{label}</span>
      <input type="checkbox" defaultChecked={defaultOn} className="accent-[#8B5CF6] h-4 w-4" />
    </label>
  );
}

function StatusRow({ label, ok, note }: { label: string; ok: boolean; note?: string }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-[12.5px] text-text-secondary">{label}</span>
      <span className={`flex items-center gap-1.5 text-[12px] ${ok ? "text-status-done" : "text-status-waiting"}`}>
        <span className={`h-1.5 w-1.5 rounded-full ${ok ? "bg-status-done" : "bg-status-waiting"}`} />
        {note ?? (ok ? "Operational" : "Degraded")}
      </span>
    </div>
  );
}
