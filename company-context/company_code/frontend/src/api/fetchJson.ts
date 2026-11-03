/**
 * Fetches JSON from the backend and converts error responses into thrown Errors.
 */
export async function fetchJson<T = unknown>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, options);
  const contentType = response.headers.get("content-type") || "";

  if (contentType.includes("application/json")) {
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || data.detail || "Request failed.");
    }

    return data;
  }

  const text = await response.text();

  if (!response.ok) {
    throw new Error(text || "Request failed.");
  }

  throw new Error(
    `Expected JSON from ${url}, but received ${contentType || "an unknown content type"}.`
  );
}
