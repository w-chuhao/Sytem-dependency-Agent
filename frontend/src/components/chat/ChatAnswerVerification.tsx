/**
 * Defines React UI components for chat answer verification.
 */
function getVerificationLabel(status) {
  switch (status) {
    case "approved":
      return "Verified";
    case "revised":
      return "Revised by verifier";
    case "unverified":
      return "Verifier unavailable";
    default:
      return "";
  }
}

/**
 * Renders verifier status, confidence, and issue details for a chat answer.
 */
export function ChatAnswerVerification({ verification }) {
  const status = String(verification?.status || "").trim();
  const label = getVerificationLabel(status);

  if (!label) {
    return null;
  }

  /**
   * Provides return.
   */
  return (
    <section className={`chat-subsection chat-verification chat-verification-${status}`}>
      <h3>{label}</h3>
      {Array.isArray(verification.issues) && verification.issues.length > 0 ? (
        <ul>
          {verification.issues.map((issue, index) => (
            <li key={`${status}-issue-${index}`}>{issue}</li>
          ))}
        </ul>
      ) : null}
    </section>
  );
}
