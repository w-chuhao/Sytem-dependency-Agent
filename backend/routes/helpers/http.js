/**
 * Send a standard JSON error response.
 *
 * @param {import("express").Response} res
 * @param {Error & { status?: number, cause?: unknown }} error
 */
export function sendError(res, error) {
  const status =
    Number.isInteger(error?.status) && error.status >= 400 && error.status <= 599
      ? error.status
      : 500;

  res.status(status).json({ error: error.message || "Request failed." });
}

/**
 * Send a standard 400 JSON response for request validation failures.
 *
 * @param {import("express").Response} res
 * @param {string} message
 */
export function badRequest(res, message) {
  res.status(400).json({ error: message });
}
