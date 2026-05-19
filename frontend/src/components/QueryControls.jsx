/**
 * Renders query mode, system search, protocol filter, and type filter controls.
 */
export function QueryControls({
  controlsRef,
  searchInputRef,
  queryMode,
  setQueryMode,
  queryModeOptions,
  isSystemSelectionMode,
  selectedSystemLabel,
  systemQuery,
  setSystemQuery,
  searchOpen,
  setSearchOpen,
  filteredSystems,
  selected,
  setSelected,
  inspectNode,
  protocolQuery,
  setProtocolQuery,
  protocolOptions,
  systemTypeQuery,
  setSystemTypeQuery,
  systemTypeOptions,
  clearInspection
}) {
  return (
    <section className="control-deck">
      <div className="controls-heading">
        <h2>Query controls</h2>
        <p>Tune the graph, isolate signals, inspect impacted systems, or add new systems and edges.</p>
      </div>
      <div className="controls" ref={controlsRef}>
        <label className="field field-compact">
          <span>Query type</span>
          <select
            value={queryMode}
            onChange={event => {
              setQueryMode(event.target.value);
              setSearchOpen(false);
            }}
          >
            {queryModeOptions.map(option => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
        {isSystemSelectionMode ? (
          <label className="field field-search">
            <span>{selectedSystemLabel}</span>
            <input
              type="search"
              placeholder="Search and select a system ID"
              value={systemQuery}
              onChange={event => {
                setSystemQuery(event.target.value);
                setSearchOpen(true);
              }}
              onFocus={() => setSearchOpen(true)}
              onKeyDown={event => {
                if (event.key === "Enter" && filteredSystems.length > 0) {
                  event.preventDefault();
                  const first = filteredSystems[0];
                  setSelected(first);
                  setSystemQuery(first);
                  inspectNode(first);
                  setSearchOpen(false);
                  searchInputRef.current?.blur();
                }
              }}
              ref={searchInputRef}
            />
            {searchOpen ? (
              <div className="system-options" role="listbox" aria-label="System suggestions">
                <button
                  type="button"
                  className={`system-option${selected === "" ? " active" : ""}`}
                  onMouseDown={event => event.preventDefault()}
                  onClick={() => {
                    setSelected("");
                    setSystemQuery("");
                    clearInspection();
                    setSearchOpen(false);
                    searchInputRef.current?.blur();
                  }}
                >
                  Select a system
                </button>
                {filteredSystems.length === 0 ? (
                  <div className="system-empty">No matching systems.</div>
                ) : (
                  filteredSystems.map(id => (
                    <button
                      key={id}
                      type="button"
                      className={`system-option${selected === id ? " active" : ""}`}
                      onMouseDown={event => event.preventDefault()}
                      onClick={() => {
                        setSelected(id);
                        setSystemQuery(id);
                        inspectNode(id);
                        setSearchOpen(false);
                        searchInputRef.current?.blur();
                      }}
                    >
                      {id}
                    </button>
                  ))
                )}
              </div>
            ) : null}
          </label>
        ) : null}
        {queryMode === "edges-by-protocol" ? (
          <label className="field">
            <span>Protocol</span>
            <select value={protocolQuery} onChange={event => setProtocolQuery(event.target.value)}>
              <option value="">Select a relationship type</option>
              {protocolOptions.map(option => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </label>
        ) : null}
        {queryMode === "systems-by-type" ? (
          <label className="field">
            <span>System type</span>
            <select value={systemTypeQuery} onChange={event => setSystemTypeQuery(event.target.value)}>
              <option value="">Select a player type</option>
              {systemTypeOptions.map(option => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </label>
        ) : null}
      </div>
    </section>
  );
}
