import type { AgentState } from "../types/research";
import { createInitialAgents } from "../data/mockData";

const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

/** GET /research/{id}/agents — current snapshot of all agent states. */
export async function getAgentStates(_researchId: string): Promise<AgentState[]> {
  await delay(150);
  return createInitialAgents();
}
