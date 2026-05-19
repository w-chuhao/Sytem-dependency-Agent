import { GoogleGenAI } from "@google/genai";

export class GeminiClientFactory {
  /**
   * Stores the API key provider used when creating Gemini SDK clients.
   */
  constructor({ apiKeyProvider = () => process.env.GEMINI_API_KEY?.trim() } = {}) {
    this.apiKeyProvider = apiKeyProvider;
  }

  /**
   * Creates a Gemini SDK client or raises a configured API error if no key exists.
   */
  create() {
    const apiKey = this.apiKeyProvider();

    if (!apiKey) {
      const error = new Error("GEMINI_API_KEY is not configured.");
      error.status = 500;
      throw error;
    }

    return new GoogleGenAI({ apiKey });
  }
}
