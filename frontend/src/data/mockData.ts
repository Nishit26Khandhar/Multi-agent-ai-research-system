import type { AgentKey, AgentState, Source, ResearchReport, ResearchSession } from "../types/research";

// All data in this file is DEMO DATA for UI demonstration purposes.
// It is not retrieved by any real agent — see api/ for the layer that
// will eventually call the real FastAPI + LangGraph backend.

export const AGENT_DEFINITIONS: Record<AgentKey, { name: string; description: string }> = {
  planner: { name: "Planner Agent", description: "Decomposes the query into research subtasks" },
  search: { name: "Search Agent", description: "Searches the web for relevant sources" },
  rag: { name: "RAG Agent", description: "Retrieves relevant internal knowledge" },
  analysis: { name: "Analysis Agent", description: "Synthesizes findings from gathered evidence" },
  verification: { name: "Verification Agent", description: "Checks claims against the evidence" },
  critic: { name: "Critic Agent", description: "Reviews research quality and flags gaps" },
  citation: { name: "Citation Agent", description: "Verifies and attaches source citations" },
  report: { name: "Report Agent", description: "Produces the final structured report" },
};

export function createInitialAgents(): AgentState[] {
  return (Object.keys(AGENT_DEFINITIONS) as AgentKey[]).map((key) => ({
    key,
    name: AGENT_DEFINITIONS[key].name,
    description: AGENT_DEFINITIONS[key].description,
    status: "idle",
  }));
}

export const EXAMPLE_QUERIES: string[] = [
  "Compare the latest RAG architectures for enterprise AI",
  "How are multi-agent systems being used in software engineering?",
  "Analyze the evolution of AI coding agents",
  "Research the latest techniques for reducing hallucinations in LLMs",
];

export const RECENT_QUERIES: string[] = [
  "Impact of Generative AI on Software Engineering",
  "Latest Advances in RAG Systems",
  "AI Agents in Enterprise Automation",
  "Transformer Architecture Analysis",
];

export const MOCK_SESSIONS: ResearchSession[] = [
  { id: "s1", query: "Latest RAG architectures", createdAt: "2026-09-18T10:22:00Z", status: "completed", sourceCount: 12, agentCount: 8 },
  { id: "s2", query: "AI agents in cybersecurity", createdAt: "2026-09-17T15:04:00Z", status: "completed", sourceCount: 18, agentCount: 8 },
  { id: "s3", query: "Enterprise LLM adoption", createdAt: "2026-09-16T09:41:00Z", status: "error", sourceCount: 9, agentCount: 8 },
];

export const MOCK_SOURCES: Source[] = [
  {
    id: "src1",
    title: "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
    domain: "arxiv.org",
    url: "https://arxiv.org/abs/2005.11401",
    type: "paper",
    relevance: 94,
    publishedDate: "2020-05-22",
    excerpt: "We explore a general-purpose fine-tuning recipe for retrieval-augmented generation (RAG)...",
  },
  {
    id: "src2",
    title: "LangGraph Documentation",
    domain: "langchain.com",
    url: "https://docs.langchain.com/oss/python/langgraph/overview",
    type: "documentation",
    relevance: 91,
    publishedDate: "2026-06-01",
    excerpt: "LangGraph is a low-level orchestration framework for building stateful, multi-agent applications...",
  },
  {
    id: "src3",
    title: "Multi-Agent Collaboration in LLM Systems",
    domain: "arxiv.org",
    url: "https://arxiv.org/abs/2402.01680",
    type: "article",
    relevance: 88,
    publishedDate: "2024-02-02",
    excerpt: "Coordinating multiple specialized agents can outperform single-agent pipelines on complex tasks...",
  },
  {
    id: "src4",
    title: "Reducing Hallucination via Self-Verification",
    domain: "aclanthology.org",
    url: "https://aclanthology.org/",
    type: "paper",
    relevance: 82,
    publishedDate: "2023-11-14",
    excerpt: "Self-verification prompting reduces factual errors by having the model check its own claims...",
  },
];

export const MOCK_REPORT: ResearchReport = {
  confidence: "high",
  executiveSummary:
    "Multi-agent AI systems have moved from research prototypes to production architectures over the past two years, driven primarily by orchestration frameworks like LangGraph that add persistent state, conditional routing, and native retry semantics on top of single-pass LLM chains.",
  keyFindings: [
    "Graph-based orchestration (vs. linear chains) is now the dominant pattern for production agentic systems.",
    "Verification and critique stages meaningfully reduce hallucination rates when paired with retrieval grounding.",
    "Persistent, inspectable state is the most cited advantage over first-generation chain-based frameworks.",
    "Citation-checking as an explicit pipeline stage is an emerging best practice for research-oriented agents.",
  ],
  detailedAnalysisMarkdown: `### Architecture patterns

Most production multi-agent research systems follow a **plan → gather → verify → synthesize** pattern, with a planner decomposing the query, parallel search/retrieval agents gathering evidence, and a verification–critic loop that can route back to search when confidence is low.

### Why this matters

This conditional routing — retrying search when verification confidence is low — is the key differentiator from earlier single-pass RAG pipelines, which had no mechanism to recover from an initial bad retrieval.`,
  evidenceNote:
    "Findings are grounded in the sources listed in the Sources panel, with each claim above traceable to at least one retrieved document.",
  limitations: [
    "Demo data only — this report is not generated from a live model in this preview.",
    "Source recency varies; some foundational papers are several years old.",
  ],
  conclusion:
    "Multi-agent orchestration with explicit verification and citation stages represents the current state of the art for research-grade AI systems, trading some latency for materially higher factual reliability.",
};
