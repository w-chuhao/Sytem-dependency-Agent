/**
 * Renders the form for creating one system and optional outgoing dependency edges.
 */
export function AddSystemForm({
  createSystemId,
  setCreateSystemId,
  createSystemType,
  setCreateSystemType,
  systemTypeOptions,
  edgeDrafts,
  addEdgeDraft,
  updateEdgeDraft,
  removeEdgeDraft,
  protocolOptions,
  handleCreateSystem,
  creating,
  createStatus
}) {
  return (
    <section className="control-deck add-system-deck">
      <div className="controls-heading">
        <h2>Add System / Edge</h2>
        <p>Merge one source player node, then add as many outgoing AFFECTS relationships as you need.</p>
      </div>
      <form className="controls add-system-form" onSubmit={handleCreateSystem}>
        <label className="field field-search">
          <span>Source system ID</span>
          <input
            type="text"
            placeholder="Enter source player name"
            value={createSystemId}
            onChange={event => setCreateSystemId(event.target.value)}
          />
        </label>
        <label className="field field-compact">
          <span>Source system type</span>
          <select
            value={createSystemType}
            onChange={event => setCreateSystemType(event.target.value)}
          >
            {systemTypeOptions.map(option => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>

        <div className="edge-builder">
          <div className="edge-builder-head">
            <h3>Relationships</h3>
            <button type="button" className="secondary-button" onClick={addEdgeDraft}>
              Add edge
            </button>
          </div>
          {edgeDrafts.length === 0 ? (
            <div className="form-status">No edges added. Submitting now will create only the source node.</div>
          ) : (
            edgeDrafts.map((edge, index) => (
              <div className="edge-row" key={edge.id}>
                <div className="edge-row-title">Relationship {index + 1}</div>
                <label className="field field-search">
                  <span>Target system ID</span>
                  <input
                    type="text"
                    placeholder="Enter target player name"
                    value={edge.targetSystemId}
                    onChange={event => updateEdgeDraft(edge.id, "targetSystemId", event.target.value)}
                  />
                </label>
                <label className="field field-compact">
                  <span>Protocol</span>
                  <select
                    value={edge.protocol}
                    onChange={event => updateEdgeDraft(edge.id, "protocol", event.target.value)}
                  >
                    {protocolOptions.map(option => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="checkbox-field">
                  <input
                    type="checkbox"
                    checked={edge.propagate}
                    onChange={event => updateEdgeDraft(edge.id, "propagate", event.target.checked)}
                  />
                  <span>Propagate</span>
                </label>
                <button
                  type="button"
                  className="secondary-button danger-button"
                  onClick={() => removeEdgeDraft(edge.id)}
                >
                  Remove
                </button>
              </div>
            ))
          )}
        </div>

        <button type="submit" className="primary-button" disabled={creating}>
          {creating ? "Saving..." : edgeDrafts.length ? "Add system + edges" : "Add system"}
        </button>
        {createStatus ? <div className="form-status">{createStatus}</div> : null}
      </form>
    </section>
  );
}
