import { renderValue } from "./ChatRenderers.jsx";

/**
 * Renders graph-agent tool calls as a compact step-by-step audit trail.
 */
export function ChatToolTrace({ toolTrace }) {
  if (!Array.isArray(toolTrace) || toolTrace.length === 0) {
    return null;
  }

  return (
    <section className="chat-subsection chat-tool-trace">
      <h3>Agent steps</h3>
      <ol className="chat-step-list">
        {toolTrace.map((step, index) => {
          const stepNumber = step?.step || index + 1;
          const toolName = step?.tool || "graph tool";
          const args = step?.args || {};
          const result = step?.result;
          const reason = String(step?.reason || "").trim();

          return (
            <li className="chat-step" key={`${toolName}-${stepNumber}-${index}`}>
              <div className="chat-step-head">
                <span>Step {stepNumber}</span>
                <strong>{toolName}</strong>
              </div>
              {reason ? <p>{reason}</p> : null}
              <div className="chat-step-grid">
                <div>
                  <span className="chat-step-label">Input</span>
                  {renderValue(args, `${toolName}-${stepNumber}-args`)}
                </div>
                <div>
                  <span className="chat-step-label">Output</span>
                  {renderValue(result, `${toolName}-${stepNumber}-result`)}
                </div>
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
