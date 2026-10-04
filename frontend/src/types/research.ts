export type AgentKey =
  | "planner"
  | "search"
  | "rag"
  | "analysis"
  | "verification"
  | "critic"
  | "citation"
  | "report";

export type AgentStatus = "idle" | "waiting" | "working" | "completed" | "error";

export interface AgentState {
  key: AgentKey;
  name: string;
  description: string;
  status: AgentStatus;
  task?: string;
  durationSeconds?: number;
}

export interface Source {
  id: string;
  title: string;
  domain: string;
  url: string;
  type: "paper" | "documentation" | "article" | "blog";
  relevance: number; // 0–100
  publishedDate?: string;
  excerpt?: string;
}

export interface Citation {
  index: number;
  sourceId: string;
  excerpt: string;
}

export interface ActivityEvent {
  id: string;
  timestamp: string;
  message: string;
}

export type ConfidenceLevel = "high" | "medium" | "low";

export interface ResearchReport {
  executiveSummary: string;
  keyFindings: string[];
  detailedAnalysisMarkdown: string;
  evidenceNote: string;
  limitations: string[];
  conclusion: string;
  confidence: ConfidenceLevel;
}

export type ResearchStatus = "idle" | "running" | "completed" | "error";

export interface ResearchSession {
  id: string;
  query: string;
  createdAt: string;
  status: ResearchStatus;
  sourceCount: number;
  agentCount: number;
}

export interface ResearchRunState {
  status: ResearchStatus;
  query: string;
  agents: AgentState[];
  sources: Source[];
  citations: Citation[];
  activity: ActivityEvent[];
  report: ResearchReport | null;
  progressPercent: number;
  errorMessage?: string;
}
