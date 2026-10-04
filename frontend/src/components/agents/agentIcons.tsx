import { ListTree, Globe, Database, BrainCircuit, ShieldCheck, Eye, Quote, FileText } from "lucide-react";
import type { AgentKey } from "../../types/research";

export const AGENT_ICONS: Record<AgentKey, typeof ListTree> = {
  planner: ListTree,
  search: Globe,
  rag: Database,
  analysis: BrainCircuit,
  verification: ShieldCheck,
  critic: Eye,
  citation: Quote,
  report: FileText,
};
