const RETRYABLE_STATUS_CODES = new Set([429, 500, 503]);
const MAX_RETRIES = 2;
const BASE_RETRY_DELAY_MS = 500;

/**
 * Waits for a retry delay before another Gemini request attempt.
 */
function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

// Gemini SDK errors are not guaranteed to expose status in one consistent
// field, so this helper checks the shapes we have seen before deciding whether
// a request should be retried or surfaced to the caller.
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
 * Converts Gemini SDK errors into stable API errors with user-facing messages.
 */
function normalizeGeminiError(error) {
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

export class GeminiModelClient {
  /**
   * Stores Gemini generation dependencies and retry configuration.
   */
  constructor({
    clientFactory,
    model,
    logger = console,
    maxRetries = MAX_RETRIES,
    retryDelayMs = BASE_RETRY_DELAY_MS
  }) {
    this.clientFactory = clientFactory;
    this.model = model;
    this.logger = logger;
    this.maxRetries = maxRetries;
    this.retryDelayMs = retryDelayMs;
  }

  /**
   * Resolves the model name, supporting static strings or lazy provider functions.
   */
  getModel() {
    return typeof this.model === "function" ? this.model() : this.model;
  }

  /**
   * Run one text generation call with bounded retry behavior and consistent
   * backend logging. The purpose string is intentionally included in the log so
   * operators can distinguish primary graph-agent calls from verifier calls.
   */
  async generateText(contents, purpose = "generation") {
    const model = this.getModel();
    const ai = this.clientFactory.create();

    for (let attempt = 0; attempt <= this.maxRetries; attempt += 1) {
      try {
        this.logger.log(`[Gemini] ${purpose} using ${model}`);
        const response = await ai.models.generateContent({ model, contents });
        return String(response.text || "").trim();
      } catch (error) {
        const status = getErrorStatus(error);
        const canRetry = RETRYABLE_STATUS_CODES.has(status) && attempt < this.maxRetries;

        if (!canRetry) {
          throw normalizeGeminiError(error);
        }

        await delay(this.retryDelayMs * 2 ** attempt);
      }
    }

    throw Object.assign(new Error("Gemini request failed after retries."), { status: 503 });
  }
}
