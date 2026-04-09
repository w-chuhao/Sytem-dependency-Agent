/**
 * Send a standard 500 JSON response using the thrown error message.
 *
 * @param {import("express").Response} res
 * @param {Error} error
 */
export function sendError(res, error) {
  res.status(500).json({ error: error.message });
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
