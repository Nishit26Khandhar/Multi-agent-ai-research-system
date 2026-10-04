import type { AgentKey, ConfidenceLevel, ResearchReport, Source } from "../types/research";

// ---------------------------------------------------------------------------
// LIVE MODE: wired to the real FastAPI + LangGraph backend
// (multi-agent-research-system/src/api/main.py). No mock data or timers
// are used below — every function here makes a real network call.
//
// If the backend isn't reachable, functions throw and the app's
// useResearch hook surfaces that as an error state in the UI.
// ---------------------------------------------------------------------------

const API_BASE = "http://127.0.0.1:8000";

export interface StartResearchResponse {
  researchId: string;
}

export interface AgentProgressEvent {
  agent: AgentKey;
  status: "working" | "completed" | "error";
  task?: string;
  durationSeconds?: number;
}

// The real backend's /v1/research/stream endpoint takes the query
// directly and does everything (start + stream) in one POST — there's
// no separate "create a research job, get an ID back" step. So
// startResearch here is just a pass-through: it hands the query text
// itself along as "researchId" so streamResearch can use it.
export async function startResearch(query: string): Promise<StartResearchResponse> {
  return { researchId: query };
}

// The graph's actual node order — used to optimistically show the next
// stage as "working" as soon as the previous one completes, since the
// backend only emits an event once a node FINISHES, not when it starts.
const STAGE_ORDER: AgentKey[] = ["planner", "search", "rag", "analysis", "verification", "critic", "citation", "report"];

// Stores the last known full graph state (populated from streamed SSE
// events) so getSources/getReport can read from it without a second
// network round trip.
let lastState: Record<string, unknown> = {};

function taskLabelFor(agent: AgentKey, data: Record<string, unknown>): string {
  switch (agent) {
    case "planner": {
      const subtasks = data.subtasks as string[] | undefined;
      return subtasks?.length ? `Generated ${subtasks.length} research subtasks` : "Planning complete";
    }
    case "search": {
      const results = data.search_results as unknown[] | undefined;
      return results?.length ? `Found ${results.length} web sources` : "Web search complete";
    }
    case "rag": {
      const ctx = data.rag_context as unknown[] | undefined;
      return ctx?.length ? `Retrieved ${ctx.length} internal documents` : "Retrieval complete";
    }
    case "verification": {
      const conf = data.confidence_level as string | undefined;
      return conf ? `Confidence: ${conf}` : "Verification complete";
    }
    case "citation": {
      const citations = data.citations as unknown[] | undefined;
      return citations?.length ? `Verified ${citations.length} citations` : "Citations complete";
    }
    default:
      return "Complete";
  }
}

export async function streamResearch(
  researchId: string, // holds the original query text (see startResearch above)
  onEvent: (event: AgentProgressEvent) => void
): Promise<void> {
  lastState = {};

  const response = await fetch(`${API_BASE}/v1/research/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query: researchId }),
  });

  if (!response.ok || !response.body) {
    throw new Error(`Backend returned ${response.status} ${response.statusText}. Is uvicorn running on port 8000?`);
  }

  // Optimistically mark the first stage as working before any event arrives.
  onEvent({ agent: "planner", status: "working" });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";

    for (const part of parts) {
      if (!part.startsWith("data: ")) continue;
      const evt = JSON.parse(part.slice(6));
      if (evt.node === "error") throw new Error(`Backend error: ${evt.error ?? "unknown"}`);
      if (evt.node === "done" || evt.node === "human_approval") continue;

      const agent = evt.node as AgentKey;
      if (!STAGE_ORDER.includes(agent)) continue;

      const data = (evt.data ?? {}) as Record<string, unknown>;
      Object.assign(lastState, data);

      onEvent({ agent, status: "completed", task: taskLabelFor(agent, data) });

      const nextIndex = STAGE_ORDER.indexOf(agent) + 1;
      if (nextIndex < STAGE_ORDER.length) {
        onEvent({ agent: STAGE_ORDER[nextIndex], status: "working" });
      }
    }
  }
}

function domainFromUrl(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

export async function getSources(_researchId: string): Promise<Source[]> {
  const raw = (lastState.search_results as Array<{ title: string; url?: string; source_url?: string; content: string; raw_snippet?: string; score?: number }>) ?? [];
  return raw.map((r, i) => {
    const url = r.source_url || r.url || "";
    return {
      id: `src-${i}`,
      title: r.title || url || `Source ${i + 1}`,
      domain: domainFromUrl(url),
      url: url || "#",
      type: "article" as const,
      relevance: Math.round((r.score ?? 0.7) * 100),
      excerpt: (r.raw_snippet || r.content)?.slice(0, 220),
    };
  });
}

export async function getReport(_researchId: string): Promise<ResearchReport> {
  const confidenceRaw = ((lastState.confidence_level as string) ?? "medium").toLowerCase();
  const confidence: ConfidenceLevel = confidenceRaw === "high" || confidenceRaw === "low" ? confidenceRaw : "medium";

  return {
    confidence,
    executiveSummary: "",
    keyFindings: [],
    // Your backend's report is already a single, well-structured markdown
    // document (it writes its own "### Executive Summary" etc. headers),
    // so it's rendered whole here via MarkdownRenderer rather than split
    // into the mock's separate structured fields.
    detailedAnalysisMarkdown: (lastState.final_report as string) ?? "_No report was produced._",
    evidenceNote: "",
    limitations: [],
    conclusion: "",
  };
}
