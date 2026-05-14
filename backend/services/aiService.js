import { GoogleGenAI } from "@google/genai";

export const GEMINI_MODEL = "gemini-3.1-flash-lite";
export const GEMINI_VERIFIER_MODEL =
  process.env.GEMINI_VERIFIER_MODEL?.trim() || "gemini-2.5-flash-lite";
const RETRYABLE_STATUS_CODES = new Set([429, 500, 503]);
const MAX_RETRIES = 2;
const BASE_RETRY_DELAY_MS = 500;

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
 * Create the Gemini client only when a request arrives so startup still works
 * even before the developer has filled in the API key.
 *
 * @returns {GoogleGenAI}
 */
function getAiClient() {
  const apiKey = process.env.GEMINI_API_KEY?.trim();

  if (!apiKey) {
    const error = new Error("GEMINI_API_KEY is not configured.");
    error.status = 500;
    throw error;
  }

  return new GoogleGenAI({ apiKey });
}

function logGeminiCall(purpose) {
  console.log(`[Gemini] ${purpose} using ${GEMINI_MODEL}`);
}

/**
 * Extract a usable HTTP-like status code from a Gemini SDK error.
 *
 * @param {any} error
 * @returns {number | null}
 */
function getErrorStatus(error) {
  const candidates = [
    error?.status,
    error?.statusCode,
    error?.code,
    error?.cause?.status,
    error?.cause?.statusCode,
    error?.response?.status
  ];

  for (const candidate of candidates) {
    const parsed = Number(candidate);
    if (Number.isInteger(parsed) && parsed >= 400 && parsed <= 599) {
      return parsed;
    }
  }

  return null;
}

/**
 * Pause before retrying a transient upstream Gemini failure.
 *
 * @param {number} ms
 * @returns {Promise<void>}
 */
function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

/**
 * Wrap upstream Gemini errors in a user-facing backend error.
 *
 * @param {any} error
 * @returns {Error & { status?: number, cause?: unknown }}
 */
function normalizeAiError(error) {
  const status = getErrorStatus(error);

  if (status === 401 || status === 403) {
    return Object.assign(new Error("Gemini rejected the API key or project configuration."), {
      status,
      cause: error
    });
  }

  if (status === 429) {
    return Object.assign(new Error("Gemini rate limit reached. Retry in a moment."), {
      status,
      cause: error
    });
  }

  if (status === 500 || status === 503) {
    return Object.assign(new Error("Gemini is temporarily unavailable. Retry in a moment."), {
      status,
      cause: error
    });
  }

  return Object.assign(new Error(error?.message || "Gemini request failed."), {
    status: status || 502,
    cause: error
  });
}

/**
 * Ask Gemini to explain the current graph query results in plain language.
 *
 * @param {Parameters<typeof buildGraphExplanationPrompt>[0]} context
 * @returns {Promise<string>}
 */
export async function explainGraphContext(context) {
  const ai = getAiClient();
  const prompt = buildGraphExplanationPrompt(context);

  for (let attempt = 0; attempt <= MAX_RETRIES; attempt += 1) {
    try {
      logGeminiCall("graph explanation");
      const response = await ai.models.generateContent({
        model: GEMINI_MODEL,
        contents: prompt
      });

      return response.text || "No explanation was returned.";
    } catch (error) {
      const status = getErrorStatus(error);
      const canRetry = RETRYABLE_STATUS_CODES.has(status) && attempt < MAX_RETRIES;

      if (!canRetry) {
        throw normalizeAiError(error);
      }

      await delay(BASE_RETRY_DELAY_MS * 2 ** attempt);
    }
  }

  throw Object.assign(new Error("Gemini request failed after retries."), { status: 503 });
}
