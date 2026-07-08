import { renderValue } from "./ChatRenderers.js";

function CapabilityData({ data }) {
  return (
    <div className="chat-capabilities">
      <section className="chat-subsection">
        <h3>Example questions</h3>
        {renderValue(data?.prompts || [], "capability-prompts")}
      </section>
      <section className="chat-subsection">
        <h3>Supported intents</h3>
        {renderValue(data?.intents || [], "capability-intents")}
      </section>
    </div>
  );
}

function CandidateChoices({ candidates, onUseSuggestion }) {
  return (
    <section className="chat-subsection">
      <h3>Probable node matches</h3>
      <div className="chat-card-grid">
        {candidates.map(candidate => (
          <div className="chat-data-card" key={candidate.systemId}>
            <div className="chat-candidate-head">
              <strong>{candidate.systemId}</strong>
              {candidate.suggestedQuestion ? (
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => onUseSuggestion(candidate.suggestedQuestion)}
                >
                  Use this node
                </button>
              ) : null}
            </div>
            {candidate.reasons?.length ? renderValue(candidate.reasons, `${candidate.systemId}-reasons`) : null}
          </div>
        ))}
      </div>
    </section>
  );
}

/**
 * Returns edge source.
 */
function getEdgeSource(edge) {
  return edge?.fromSystem || edge?.from || edge?.source || edge?.properties?.source || "";
}

/**
 * Returns edge target.
 */
function getEdgeTarget(edge) {
  return edge?.toSystem || edge?.to || edge?.target || edge?.properties?.target || "";
}

function edgeLabel(edge) {
  const source = getEdgeSource(edge);
  const target = getEdgeTarget(edge);
  const protocol = edge?.protocol || edge?.properties?.protocol || "AFFECTS";
  return source && target ? `${source} -> ${target} via ${protocol}` : `Dependency via ${protocol}`;
}

function edgeMeta(edge) {
  return [
    edge?.interactionType ? `interaction: ${edge.interactionType}` : "",
    edge?.impact ? `impact: ${edge.impact}` : "",
    typeof edge?.propagate === "boolean" ? `propagate: ${edge.propagate ? "true" : "false"}` : "",
    edge?.reason ? edge.reason : ""
  ].filter(Boolean);
}

function ResultList({ items, renderItem, emptyText = "No results returned." }) {
  if (!items.length) {
    return <div className="status">{emptyText}</div>;
  }

  return (
    <ol className="chat-list">
      {items.map((item, index) => (
        <li key={index}>{renderItem(item)}</li>
      ))}
    </ol>
  );
}

function EdgeResults({ edges }) {
  return (
    <section className="chat-subsection">
      <h3>Results</h3>
      <ResultList
        items={edges}
        renderItem={edge => (
          <>
            <strong>{edgeLabel(edge)}</strong>
            {edgeMeta(edge).length ? (
              <ul>
                {edgeMeta(edge).map((detail, index) => (
                  <li key={index}>{detail}</li>
                ))}
              </ul>
            ) : null}
          </>
        )}
      />
    </section>
  );
}

function SystemResults({ systems }) {
  return (
    <section className="chat-subsection">
      <h3>Results</h3>
      <ResultList items={systems} renderItem={system => <span>{String(system)}</span>} />
    </section>
  );
}

function GroupResults({ groups }) {
  return (
    <section className="chat-subsection">
      <h3>Results</h3>
      <ResultList
        items={groups}
        renderItem={group => {
          const [groupKey, groupValue] = Object.entries(group).find(
            ([key]) => !["systems", "edges", "count"].includes(key)
          ) || ["group", "Unknown"];
          const systems = Array.isArray(group.systems) ? group.systems : [];
          const edges = Array.isArray(group.edges) ? group.edges : [];
          const count = group.count ?? (systems.length || edges.length);
          return (
            <>
              <strong>{String(groupValue)}</strong>
              <span> ({count} result{count === 1 ? "" : "s"})</span>
              {systems.length ? <ResultList items={systems} renderItem={system => <span>{String(system)}</span>} /> : null}
              {edges.length ? <ResultList items={edges} renderItem={edge => <span>{edgeLabel(edge)}</span>} /> : null}
              {!systems.length && !edges.length ? <span className="panel-caption"> grouped by {groupKey}</span> : null}
            </>
          );
        }}
      />
    </section>
  );
}

function CountResults({ data }) {
  const counts = Object.entries(data).filter(([, value]) => typeof value === "number");
  if (!counts.length) return null;
  return (
    <section className="chat-subsection">
      <h3>Results</h3>
      <dl className="chat-detail-list">
        {counts.map(([key, value]) => (
          <div className="chat-detail-row" key={key}>
            <dt>{key}</dt>
            <dd>{String(value)}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

function GraphResults({ data }) {
  const hasEdgeArray = Array.isArray(data?.edges);
  const hasNodeArray = Array.isArray(data?.nodes);
  const edges = Array.isArray(data?.edges) ? data.edges : [];
  const nodes = Array.isArray(data?.nodes) ? data.nodes : [];
  if (hasEdgeArray) {
    return <EdgeResults edges={edges} />;
  }
  if (hasNodeArray) {
    return <SystemResults systems={nodes.map(node => node?.id).filter(Boolean)} />;
  }
  return null;
}

function FriendlyResultData({ data }) {
  if (Array.isArray(data)) {
    if (data.every(item => typeof item !== "object" || item === null)) {
      return <SystemResults systems={data} />;
    }
    if (data.every(item => getEdgeSource(item) || getEdgeTarget(item))) {
      return <EdgeResults edges={data} />;
    }
    return null;
  }

  if (!data || typeof data !== "object") {
    return null;
  }

  if (Array.isArray(data.nodes) || Array.isArray(data.edges)) {
    return <GraphResults data={data} />;
  }
  if (Array.isArray(data.groups)) {
    return <GroupResults groups={data.groups} />;
  }
  if (Array.isArray(data.edges)) {
    return <EdgeResults edges={data.edges} />;
  }
  if (Array.isArray(data.systems)) {
    return <SystemResults systems={data.systems} />;
  }
  return <CountResults data={data} />;
}

/**
 * Renders user-facing structured chat data without dumping raw nested payloads.
 */
export function ChatResultData({ result, onUseSuggestion }) {
  if (Array.isArray(result?.candidates) && result.candidates.length > 0) {
    return <CandidateChoices candidates={result.candidates} onUseSuggestion={onUseSuggestion} />;
  }

  if (!result?.data) {
    return null;
  }

  if (result.intent === "listCapabilities") {
    return <CapabilityData data={result.data} />;
  }

  return <FriendlyResultData data={result.data} />;
}
