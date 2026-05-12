const MAX_CONVERSATION_TURNS = 6;
const FOLLOW_UP_HINT_PATTERN =
  /\b(it|that|this|those|these|them|same|again|also|instead|what about|how about|and)\b/i;

function normalizeConversationTurn(turn) {
  const role = turn?.role === "assistant" ? "assistant" : "user";
  const message = String(turn?.message || turn?.content || "").trim();
  const intent = typeof turn?.intent === "string" ? turn.intent : null;
  const answer = String(turn?.answer || "").trim();
  const params = {
    systemId: turn?.params?.systemId ? String(turn.params.systemId).trim() : null,
    protocol: turn?.params?.protocol ? String(turn.params.protocol).trim() : null,
    systemType: turn?.params?.systemType ? String(turn.params.systemType).trim() : null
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

// Keep only a short, structured history window so follow-up interpretation can
// reuse prior graph context without turning the route into an unbounded memory store.
export function normalizeConversationHistory(history) {
  if (!Array.isArray(history)) {
    return [];
  }

  return history
    .map(normalizeConversationTurn)
    .filter(Boolean)
    .slice(-MAX_CONVERSATION_TURNS);
}

export function normalizeIntentClassifierOutput(parsed) {
  const normalized = {
    status:
      parsed?.status === "ok" || parsed?.status === "needs_clarification"
        ? parsed.status
        : "unsupported",
    intent: typeof parsed?.intent === "string" ? parsed.intent : null,
    params: {
      systemId: parsed?.params?.systemId ? String(parsed.params.systemId).trim() : null,
      protocol: parsed?.params?.protocol ? String(parsed.params.protocol).trim() : null,
      systemType: parsed?.params?.systemType ? String(parsed.params.systemType).trim() : null
    },
    message: String(parsed?.message || "").trim(),
    // Confidence lets the backend distinguish a strong semantic route from a
    // weak best guess before deciding whether to execute a fixed graph query.
    confidence: Number.isFinite(Number(parsed?.confidence)) ? Number(parsed.confidence) : 0,
    reason: String(parsed?.reason || "").trim(),
    alternatives: Array.isArray(parsed?.alternatives)
      ? parsed.alternatives.map(value => String(value).trim()).filter(Boolean).slice(0, 3)
      : []
  };

  if (normalized.confidence < 0) {
    normalized.confidence = 0;
  } else if (normalized.confidence > 1) {
    normalized.confidence = 1;
  }

  return normalized;
}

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

function isLikelyFollowUp(question) {
  return FOLLOW_UP_HINT_PATTERN.test(String(question || "").toLowerCase());
}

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
