import { GeminiClientFactory } from "./graphAgent/GeminiClientFactory.js";
import { GeminiModelClient } from "./graphAgent/GeminiModelClient.js";

export const GEMINI_MODEL = "gemini-3.1-flash-lite";
export const GEMINI_VERIFIER_MODEL =
  process.env.GEMINI_VERIFIER_MODEL?.trim() || "gemini-2.5-flash-lite";

const graphExplanationModelClient = new GeminiModelClient({
  clientFactory: new GeminiClientFactory(),
  model: GEMINI_MODEL
});

/**
 * Build a plain-text prompt from the current graph query state so the model sees
 * the same data the user is looking at in the UI.
 *
 * @param {{
 *   queryMode: string,
 *   selected: string,
 *   inspected: { type: string, title: string, properties: Record<string, unknown> } | null,
 *   affected: string[],
 *   rootCauses: { systemId: string, minHops: number }[],
 *   protocolQuery: string,
 *   protocolEdges: { fromSystem: string, toSystem: string, protocol: string }[],
 *   systemTypeQuery: string,
 *   typedSystems: string[]
 * }} context
 * @returns {string}
 */
function buildGraphExplanationPrompt(context) {
  const {
    queryMode,
    selected,
    inspected,
    affected,
    rootCauses,
    protocolQuery,
    protocolEdges,
    systemTypeQuery,
    typedSystems
  } = context;

  return [
    "You are helping explain dependency graph results to an operator.",
    "Keep the answer concise, factual, and easy to scan.",
    "Use short paragraphs or a short bullet list.",
    "If the provided data is sparse, explicitly say what is missing instead of inventing details.",
    "",
    `Query mode: ${queryMode || "unknown"}`,
    `Selected system: ${selected || "none"}`,
    `Inspected element: ${inspected ? JSON.stringify(inspected) : "none"}`,
    `Affected systems: ${JSON.stringify(affected || [])}`,
    `Root causes: ${JSON.stringify(rootCauses || [])}`,
    `Protocol filter: ${protocolQuery || "none"}`,
    `Protocol edges: ${JSON.stringify(protocolEdges || [])}`,
    `System type filter: ${systemTypeQuery || "none"}`,
    `Typed systems: ${JSON.stringify(typedSystems || [])}`,
    "",
    "Explain what the current result means, what stands out, and what the operator should inspect next."
  ].join("\n");
}

/**
 * Ask Gemini to explain the current graph query results in plain language.
 *
 * @param {Parameters<typeof buildGraphExplanationPrompt>[0]} context
 * @returns {Promise<string>}
 */
export async function explainGraphContext(context) {
  const prompt = buildGraphExplanationPrompt(context);
  const explanation = await graphExplanationModelClient.generateText(prompt, "graph explanation");
  return explanation || "No explanation was returned.";
}
