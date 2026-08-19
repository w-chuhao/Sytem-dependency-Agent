import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { DashboardShell } from "./components/DashboardShell.js";
import { GraphWorkspace } from "./components/GraphWorkspace.js";
import { ImportWorkspace } from "./components/ImportWorkspace.js";
import { MemoryReviewWorkspace } from "./components/MemoryReviewWorkspace.js";
import { useCsvImport } from "./hooks/useCsvImport.js";
import { useGraphChat } from "./hooks/useGraphChat.js";
import { useGraphWorkspace } from "./hooks/useGraphWorkspace.js";
import { useEvidenceImport } from "./hooks/useEvidenceImport.js";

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
  const { evidenceProps } = useEvidenceImport();

  return (
    <BrowserRouter>
      <DashboardShell {...dashboardProps}>
        <Routes>
          <Route path="/" element={<Navigate to="/graph" replace />} />
          <Route path="/graph" element={<GraphWorkspace {...graphWorkspaceProps} {...chatProps} />} />
          <Route path="/import" element={<ImportWorkspace {...importProps} evidenceProps={evidenceProps} />} />
          <Route path="/memory-review" element={<MemoryReviewWorkspace />} />
          <Route path="*" element={<Navigate to="/graph" replace />} />
        </Routes>
      </DashboardShell>
    </BrowserRouter>
  );
}

export default App;
