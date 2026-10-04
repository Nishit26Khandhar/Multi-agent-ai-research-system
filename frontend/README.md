# ResearchAI — Multi-Agent Research System Frontend

A premium, dark-themed frontend for the Multi-Agent AI Research System. Built with React, TypeScript, Vite, and Tailwind CSS v4.

## Setup

```bash
npm install
npm run dev
```

Opens at `http://localhost:5173`. Also try:

```bash
npm run build     # production build, output to dist/
npm run preview   # serve the production build locally
```

## What's real vs. mocked right now

Every visual state in this app is fully functional — typing a query, hitting
**Start Research**, watching all 8 agents transition through
idle → working → completed live, sources appearing, the activity log
streaming, and the final report rendering with citations. None of it is a
static mockup.

What *is* mocked: the actual research content. `src/data/mockData.ts` holds
demo agents/sources/report text, and `src/api/researchApi.ts` simulates the
timing of a real run with `setTimeout` delays instead of calling a live
backend.

## Connecting to your real FastAPI + LangGraph backend

This is the one file that needs to change: **`src/api/researchApi.ts`**.
Nothing else in the app references mock data directly — every component
gets its data through this API layer (`researchApi.ts`, `agentApi.ts`,
`sourceApi.ts`), by design, so swapping mock timers for real `fetch` calls
here is a contained change.

Your existing FastAPI backend (`src/api/main.py` in the main project) already
exposes a matching-shaped endpoint:

```
POST /v1/research/stream   (Server-Sent Events)
```

To wire it up, replace the body of `streamResearch()` in `researchApi.ts`
with a real SSE consumer, e.g.:

```ts
export async function streamResearch(
  researchId: string,
  onEvent: (event: AgentProgressEvent) => void
): Promise<void> {
  const response = await fetch("http://127.0.0.1:8000/v1/research/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query: researchId }), // pass the actual query through
  });
  const reader = response.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop()!;
    for (const part of parts) {
      if (!part.startsWith("data: ")) continue;
      const evt = JSON.parse(part.slice(6));
      // map evt.node / evt.data to AgentProgressEvent here
    }
  }
}
```

You'll also want CORS enabled on the FastAPI backend (already added if
you're using the version built earlier in this project) so the browser
allows the cross-origin request from `localhost:5173` to `localhost:8000`.

## Project structure

```
src/
├── api/            researchApi.ts, agentApi.ts, sourceApi.ts — the ONLY
│                   place that needs to change to go live
├── components/
│   ├── layout/      Sidebar, Header, IntelligencePanel (right panel)
│   ├── research/    ResearchInput, LandingView, ActiveResearchView, ResearchProgress
│   ├── agents/      AgentCard, AgentTimeline, agentIcons
│   ├── sources/     SourceCard, SearchResultCard
│   ├── report/      ResearchReport, MarkdownRenderer, CitationCard
│   └── common/      StatusIndicator, States (Empty/Loading/Error), SettingsPanel
├── data/mockData.ts  all demo data, clearly separated from API logic
├── hooks/useResearch.ts   the state machine driving the whole run
├── pages/Workspace.tsx    landing/active/report states of the main view
├── types/research.ts      shared TypeScript types
└── App.tsx                composition root
```

## Known simplifications (honest notes)

- The spec asked for separate `Home.tsx` / `Research.tsx` pages. Since the
  landing view and active-research view are the *same* workspace
  transforming based on state (not separate routes), they're implemented as
  one stateful `Workspace` component, with `pages/index.ts` re-exporting it
  under both names for discoverability.
- No `react-router` — Settings is a modal, not a route. Easy to add later
  if you want shareable URLs per research session.
- `MarkdownRenderer` is a small hand-written renderer covering exactly what
  agent reports use (headings, bold, lists, paragraphs) — not a full
  CommonMark implementation. Your real backend's reports use tables, so
  swap in `marked` or `react-markdown` before a live demo if you want
  tables to render.
- Settings panel is fully styled and interactive but doesn't persist
  choices anywhere yet — wire it to local state or a backend config
  endpoint when ready.

## Verified before delivery

`npx tsc --noEmit` and `npm run build` both pass clean — no type errors,
production bundle builds successfully (~269KB JS, ~27KB CSS gzipped to
~82KB/~6KB).
