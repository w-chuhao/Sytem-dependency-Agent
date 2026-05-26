import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { DashboardShell } from "./components/DashboardShell.jsx";
import { GraphWorkspace } from "./components/GraphWorkspace.jsx";
import { ImportWorkspace } from "./components/ImportWorkspace.jsx";
import { useCsvImport } from "./hooks/useCsvImport.js";
import { useGraphChat } from "./hooks/useGraphChat.js";
import { useGraphWorkspace } from "./hooks/useGraphWorkspace.js";

/**
 * Wires application routes to page-level state orchestration hooks.
 */
function App() {
  const {
    dashboardProps,
    graphWorkspaceProps,
    applyChatGraphAction,
    refreshAll
  } = useGraphWorkspace();
  const { chatProps } = useGraphChat({ onGraphAction: applyChatGraphAction });
  const { importProps } = useCsvImport({ refreshAll });

  return (
    <BrowserRouter>
      <DashboardShell {...dashboardProps}>
        <Routes>
          <Route path="/" element={<Navigate to="/graph" replace />} />
          <Route path="/graph" element={<GraphWorkspace {...graphWorkspaceProps} {...chatProps} />} />
          <Route path="/import" element={<ImportWorkspace {...importProps} />} />
          <Route path="*" element={<Navigate to="/graph" replace />} />
        </Routes>
      </DashboardShell>
    </BrowserRouter>
  );
}

export default App;
