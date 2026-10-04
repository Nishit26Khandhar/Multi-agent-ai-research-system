import type { Source } from "../types/research";
import { MOCK_SOURCES } from "../data/mockData";

const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

/** GET /research/{id}/sources — sources retrieved for a research run. */
export async function fetchSources(_researchId: string): Promise<Source[]> {
  await delay(150);
  return MOCK_SOURCES;
}

export async function fetchSourceById(sourceId: string): Promise<Source | undefined> {
  await delay(80);
  return MOCK_SOURCES.find((s) => s.id === sourceId);
}
