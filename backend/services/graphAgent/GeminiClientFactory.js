import { GoogleGenAI } from "@google/genai";

export class GeminiClientFactory {
  constructor({ apiKeyProvider = () => process.env.GEMINI_API_KEY?.trim() } = {}) {
    this.apiKeyProvider = apiKeyProvider;
  }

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
