import { NavLink, useLocation } from "react-router-dom";

/**
 * Provides the persistent application frame used by all dashboard routes.
 */
export function DashboardShell({ graph, activeMatchCount, selected, children }) {
  const location = useLocation();
  const onImportPage = location.pathname.startsWith("/import");
  const onMemoryPage = location.pathname.startsWith("/memory-review");
  const onGraphPage = !onImportPage && !onMemoryPage;
  const title = onMemoryPage ? "Memory review" : onImportPage ? "CSV import" : "Dependency graph";
  const description = onMemoryPage
    ? "Review pending operational memories before they become shared recall context."
    : onImportPage
      ? "Preview dependency rows, fix validation issues, then apply imports to Neo4j."
      : "Explore service topology, inspect relationships, and ask graph-grounded questions.";

  return (
    <div className={`dashboard-shell${onGraphPage ? " dashboard-shell-graph" : ""}`}>
      <aside className="dashboard-nav" aria-label="Primary navigation">
        <div className="brand-block">
          <span className="brand-kicker">HTX</span>
          <strong>System Dependency</strong>
        </div>
        <nav className="nav-links">
          <NavLink to="/graph">Graph</NavLink>
          <NavLink to="/import">Import</NavLink>
          <NavLink to="/memory-review">Memory</NavLink>
        </nav>
      </aside>

      <div className="dashboard-main">
        <header className="dashboard-header">
          <div>
            <p className="page-kicker">Operations console</p>
            <h1>{title}</h1>
            <p>{description}</p>
          </div>
          <div className="header-metrics" aria-label="Graph status">
            <span><strong>{graph.nodes.length ? "Live" : "Booting"}</strong> status</span>
            <span><strong>{graph.nodes.length}</strong> systems</span>
            <span><strong>{graph.edges.length}</strong> links</span>
            <span><strong>{activeMatchCount}</strong> matches</span>
            <span><strong>{selected || "None"}</strong> selected</span>
          </div>
        </header>
        {children}
      </div>
    </div>
  );
}
