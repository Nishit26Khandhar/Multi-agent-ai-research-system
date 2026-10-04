import { useCallback, useRef, useState } from "react";
import type { ActivityEvent, ResearchRunState } from "../types/research";
import { createInitialAgents } from "../data/mockData";
import { startResearch, streamResearch, getSources, getReport } from "../api/researchApi";

const TOTAL_AGENTS = 8;

function makeActivity(message: string): ActivityEvent {
  return {
    id: `${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
    timestamp: new Date().toLocaleTimeString("en-US", { hour12: false }),
    message,
  };
}

const initialState: ResearchRunState = {
  status: "idle",
  query: "",
  agents: createInitialAgents(),
  sources: [],
  citations: [],
  activity: [],
  report: null,
  progressPercent: 0,
};

export function useResearch() {
  const [state, setState] = useState<ResearchRunState>(initialState);
  const cancelledRef = useRef(false);

  const reset = useCallback(() => {
    cancelledRef.current = true;
    setState(initialState);
  }, []);

  const run = useCallback(async (query: string) => {
    cancelledRef.current = false;
    setState({
      ...initialState,
      status: "running",
      query,
      activity: [makeActivity(`Research started: "${query}"`)],
    });

    try {
      const { researchId } = await startResearch(query);
      let completed = 0;

      await streamResearch(researchId, (event) => {
        if (cancelledRef.current) return;

        setState((prev) => {
          const agents = prev.agents.map((a) =>
            a.key === event.agent
              ? {
                  ...a,
                  status: event.status,
                  task: event.status === "working" ? event.task : a.task,
                  durationSeconds: event.durationSeconds ?? a.durationSeconds,
                }
              : a
          );

          if (event.status === "completed") completed += 1;

          const activityMsg =
            event.status === "working"
              ? `${prev.agents.find((a) => a.key === event.agent)?.name ?? event.agent} started: ${event.task}`
              : `${prev.agents.find((a) => a.key === event.agent)?.name ?? event.agent} completed`;

          return {
            ...prev,
            agents,
            progressPercent: Math.round((completed / TOTAL_AGENTS) * 100),
            activity: [...prev.activity, makeActivity(activityMsg)],
          };
        });
      });

      if (cancelledRef.current) return;

      const [sources, report] = await Promise.all([getSources("r"), getReport("r")]);
      if (cancelledRef.current) return;

      setState((prev) => ({
        ...prev,
        status: "completed",
        sources,
        report,
        progressPercent: 100,
        activity: [...prev.activity, makeActivity("Final report ready")],
      }));
    } catch (err) {
      if (cancelledRef.current) return;
      setState((prev) => ({
        ...prev,
        status: "error",
        errorMessage: err instanceof Error ? err.message : "An agent was unable to complete its task.",
      }));
    }
  }, []);

  return { state, run, reset };
}
