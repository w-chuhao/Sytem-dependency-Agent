const MAX_CONVERSATION_TURNS = 6;
const FOLLOW_UP_HINT_PATTERN =
  /\b(it|that|this|those|these|them|same|again|also|instead|what about|how about|and)\b/i;

/**
 * Normalizes one raw conversation turn into the compact history shape.
 */
function normalizeConversationTurn(turn) {
  const role = turn?.role === "assistant" ? "assistant" : "user";
  let rawMessage = turn?.message;
  if (!rawMessage) {
    rawMessage = turn?.content;
  }

  const message = String(rawMessage || "").trim();
  const intent = typeof turn?.intent === "string" ? turn.intent : null;
  const answer = String(turn?.answer || "").trim();
  const params = {
    systemId: normalizeOptionalString(turn?.params?.systemId),
    protocol: normalizeOptionalString(turn?.params?.protocol),
    systemType: normalizeOptionalString(turn?.params?.systemType)
  };

  if (!message && !answer && !intent && !params.systemId && !params.protocol && !params.systemType) {
    return null;
  }

  return {
    role,
    message,
    answer,
    intent,
    params
  };
}

/**
 * Converts optional values into trimmed strings or null.
 */
function normalizeOptionalString(value) {
  if (!value) {
    return null;
  }

  const normalized = String(value).trim();
  return normalized || null;
}

// Keep only a short, structured history window so follow-up interpretation can
// reuse prior graph context without turning the route into an unbounded memory store.
export function normalizeConversationHistory(history) {
  if (!Array.isArray(history)) {
    return [];
  }

  const normalizedHistory = [];

  for (const turn of history) {
    const normalizedTurn = normalizeConversationTurn(turn);

    if (normalizedTurn) {
      normalizedHistory.push(normalizedTurn);
    }
  }

  return normalizedHistory.slice(-MAX_CONVERSATION_TURNS);
}

/**
 * Restricts classifier status values to the supported backend states.
 */
function normalizeClassificationStatus(status) {
  if (status === "ok") {
    return "ok";
  }

  if (status === "needs_clarification") {
    return "needs_clarification";
  }

  return "unsupported";
}

/**
 * Normalizes alternative suggestions and limits them to three items.
 */
function normalizeAlternatives(alternatives) {
  if (!Array.isArray(alternatives)) {
    return [];
  }

  const normalized = [];

  for (const alternative of alternatives) {
    const value = String(alternative).trim();

    if (value) {
      normalized.push(value);
    }

    if (normalized.length === 3) {
      break;
    }
  }

  return normalized;
}

/**
 * Converts classifier confidence into a number between 0 and 1.
 */
function normalizeConfidence(confidence) {
  const parsed = Number(confidence);

  if (!Number.isFinite(parsed)) {
    return 0;
  }

  if (parsed < 0) {
    return 0;
  }

  if (parsed > 1) {
    return 1;
  }

  return parsed;
}

/**
 * Converts raw classifier JSON into the stable intent-classification shape.
 */
export function normalizeIntentClassifierOutput(parsed) {
  return {
    status: normalizeClassificationStatus(parsed?.status),
    intent: typeof parsed?.intent === "string" ? parsed.intent : null,
    params: {
      systemId: normalizeOptionalString(parsed?.params?.systemId),
      protocol: normalizeOptionalString(parsed?.params?.protocol),
      systemType: normalizeOptionalString(parsed?.params?.systemType)
    },
    message: String(parsed?.message || "").trim(),
    // Confidence lets the backend distinguish a strong semantic route from a
    // weak best guess before deciding whether to execute a fixed graph query.
    confidence: normalizeConfidence(parsed?.confidence),
    reason: String(parsed?.reason || "").trim(),
    alternatives: normalizeAlternatives(parsed?.alternatives)
  };
}

/**
 * Extracts the latest reusable graph parameters from prior conversation turns.
 */
function deriveConversationContext(history) {
  // Walk backward so follow-up questions reuse the most recent concrete graph
  // parameters. This is what lets "what about root causes?" inherit the prior
  // systemId without storing unbounded free-form chat memory.
  const context = {
    lastIntent: null,
    systemId: null,
    protocol: null,
    systemType: null
  };

  for (let index = history.length - 1; index >= 0; index -= 1) {
    const turn = history[index];

    if (!context.lastIntent && turn.intent) {
      context.lastIntent = turn.intent;
    }

    if (!context.systemId && turn.params?.systemId) {
      context.systemId = turn.params.systemId;
    }

    if (!context.protocol && turn.params?.protocol) {
      context.protocol = turn.params.protocol;
    }

    if (!context.systemType && turn.params?.systemType) {
      context.systemType = turn.params.systemType;
    }

    if (context.lastIntent && context.systemId && context.protocol && context.systemType) {
      break;
    }
  }

  return context;
}

/**
 * Detects whether a question likely depends on prior conversation context.
 */
function isLikelyFollowUp(question) {
  return FOLLOW_UP_HINT_PATTERN.test(String(question || "").toLowerCase());
}

/**
 * Fills missing follow-up parameters from recent conversation context.
 */
export function applyConversationFallback(question, classification, history, systemIdIntents) {
  const context = deriveConversationContext(history);
  const next = {
    ...classification,
    params: {
      systemId: classification?.params?.systemId || null,
      protocol: classification?.params?.protocol || null,
      systemType: classification?.params?.systemType || null
    }
  };

  if (!isLikelyFollowUp(question)) {
    return next;
  }

  // Only fill missing parameters. If Gemini or the heuristic classifier already
  // extracted a system/protocol/type from the current question, keep that newer
  // value.
  if (systemIdIntents.has(next.intent) && !next.params.systemId && context.systemId) {
    next.params.systemId = context.systemId;
    next.status = "ok";
    next.message = `Reused ${context.systemId} from the previous turn.`;
  }

  if (next.intent === "getEdgesByProtocol" && !next.params.protocol && context.protocol) {
    next.params.protocol = context.protocol;
    next.status = "ok";
    next.message = `Reused protocol ${context.protocol} from the previous turn.`;
  }

  if (next.intent === "getSystemsByType" && !next.params.systemType && context.systemType) {
    next.params.systemType = context.systemType;
    next.status = "ok";
    next.message = `Reused system type ${context.systemType} from the previous turn.`;
  }

  return next;
}
