/**
 * Defines React hooks for use graph workspace.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { explainGraphContext } from "../api/aiApi.js";
import { buildChatGraphAction } from "../graph/chatGraphAction.js";
import { buildGraphElements } from "../graph/elements.js";
import { GraphInspectionFactory } from "../graph/inspection.js";
import { buildStylesheet } from "../graph/stylesheet.js";
import { readCyTheme } from "../graph/theme.js";
import {
  buildGraphHighlightSets,
  buildGraphLookups,
  getActiveMatchCount,
  getSelectedResultsLabel
} from "../graph/viewState.js";
import { useGraphData } from "./useGraphData.js";

/**
 * Owns graph page state, Cytoscape interactions, highlighting, and AI explanations.
 */
export function useGraphWorkspace() {
  const [queryMode, setQueryMode] = useState("impact-analysis");
  const [protocolQuery, setProtocolQuery] = useState("");
  const [systemTypeQuery, setSystemTypeQuery] = useState("");
  const [selected, setSelected] = useState("");
  const [inspected, setInspected] = useState(null);
  const [aiSummary, setAiSummary] = useState("");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");
  const cyRef = useRef(null);
  const cyTheme = useState(() => readCyTheme())[0];

  const {
    graph,
    affected,
    rootCauses,
    protocolEdges,
    typedSystems,
    loading,
    error,
    refreshAll
  } = useGraphData({ queryMode, selected, protocolQuery, systemTypeQuery });

  const {
    affectedSet,
    rootCauseSet,
    protocolNodeSet,
    typedSystemSet
  } = useMemo(
    () => buildGraphHighlightSets({ affected, rootCauses, protocolEdges, typedSystems }),
    [affected, protocolEdges, rootCauses, typedSystems]
  );
  const { nodeLookup, edgeLookup } = useMemo(() => buildGraphLookups(graph), [graph]);
  /**
   * Provides inspection factory.
   */
  const inspectionFactory = useMemo(
    () => new GraphInspectionFactory({ nodeLookup, edgeLookup }),
    [edgeLookup, nodeLookup]
  );
  const activeMatchCount = getActiveMatchCount({
    queryMode,
    affected,
    rootCauses,
    protocolEdges,
    typedSystems
  });
  const selectedResultsLabel = getSelectedResultsLabel(queryMode);

  /**
   * Provides elements.
   */
  const elements = useMemo(
    () => buildGraphElements({
      graph,
      selected,
      queryMode,
      affectedSet,
      protocolNodeSet,
      typedSystemSet,
      rootCauseSet
    }),
    [affectedSet, graph, protocolNodeSet, queryMode, rootCauseSet, selected, typedSystemSet]
  );
  /**
   * Provides stylesheet.
   */
  const stylesheet = useMemo(() => buildStylesheet(cyTheme), [cyTheme]);

  /**
   * Provides inspect node.
   */
  const inspectNode = useCallback(
    id => setInspected(inspectionFactory.node(id)),
    [inspectionFactory]
  );
  /**
   * Provides inspect edge.
   */
  const inspectEdge = useCallback(
    (source, target) => setInspected(inspectionFactory.edge(source, target)),
    [inspectionFactory]
  );
  /**
   * Provides clear inspection.
   */
  const clearInspection = useCallback(() => setInspected(null), []);

  /**
   * Provides fit graph action.
   */
  const fitGraphAction = useCallback(action => {
    const cy = cyRef.current;
    if (!cy || !action) return;

    if (action.fit === "selected" && action.selected) {
      const node = cy.getElementById(action.selected);
      if (node?.length) {
        cy.fit(node.closedNeighborhood(), 90);
        return;
      }
    }

    if (action.fit === "nodes" && action.nodeIds?.length) {
      const collection = action.nodeIds
        .map(id => cy.getElementById(id))
        .filter(node => node?.length)
        .reduce((items, node) => items.union(node), cy.collection());

      if (collection.length) {
        cy.fit(collection.closedNeighborhood(), 90);
        return;
      }
    }

    cy.fit(cy.elements(), 40);
  }, []);

  /**
   * Provides fit selected.
   */
  const fitSelected = useCallback(() => {
    const cy = cyRef.current;
    if (!cy) return;

    if (selected) {
      const node = cy.getElementById(selected);
      if (node?.length) {
        cy.fit(node.closedNeighborhood(), 90);
        return;
      }
    }

    cy.fit(cy.elements(), 40);
  }, [selected]);

  /**
   * Provides reset view.
   */
  const resetView = useCallback(() => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.fit(cy.elements(), 40);
  }, []);

  /**
   * Provides reset graph state.
   */
  const resetGraphState = useCallback(() => {
    setQueryMode("impact-analysis");
    setSelected("");
    setProtocolQuery("");
    setSystemTypeQuery("");
    clearInspection();
    setAiSummary("");
    setAiError("");
    resetView();
  }, [clearInspection, resetView]);

  /**
   * Applies chat graph action.
   */
  const applyChatGraphAction = useCallback(
    result => {
      const action = buildChatGraphAction(result);
      if (!action) return;

      if (action.type === "impact-analysis" || action.type === "root-cause-analysis") {
        setQueryMode(action.type);
        setSelected(action.selected);
        setProtocolQuery("");
        setSystemTypeQuery("");
        inspectNode(action.selected);
      } else if (action.type === "select-system") {
        setSelected(action.selected);
        inspectNode(action.selected);
      } else if (action.type === "systems-by-type") {
        setQueryMode("systems-by-type");
        setSelected("");
        setProtocolQuery("");
        setSystemTypeQuery(action.systemTypeQuery);
        clearInspection();
      } else if (action.type === "edges-by-protocol") {
        setQueryMode("edges-by-protocol");
        setSelected("");
        setProtocolQuery(action.protocolQuery);
        setSystemTypeQuery("");
        clearInspection();
      }

      window.setTimeout(() => fitGraphAction(action), 150);
    },
    [clearInspection, fitGraphAction, inspectNode]
  );

  /**
   * Handles explain results.
   */
  const handleExplainResults = useCallback(async () => {
    setAiLoading(true);
    setAiError("");

    try {
      const data = await explainGraphContext({
        queryMode,
        selected,
        inspected,
        affected,
        rootCauses,
        protocolQuery,
        protocolEdges,
        systemTypeQuery,
        typedSystems
      });
      setAiSummary(data.text || "");
    } catch (error) {
      setAiError(error.message);
    } finally {
      setAiLoading(false);
    }
  }, [
    affected,
    inspected,
    protocolEdges,
    protocolQuery,
    queryMode,
    rootCauses,
    selected,
    systemTypeQuery,
    typedSystems
  ]);

  useEffect(() => {
    if (!selected) {
      setInspected(current => (current?.type === "edge" ? current : null));
      return;
    }

    const selectedNode = nodeLookup.get(selected) as { id: string } | undefined;
    if (!selectedNode) return;

    setInspected(current => {
      if (current?.type === "edge") {
        return current;
      }

      return inspectionFactory.node(selectedNode.id);
    });
  }, [inspectionFactory, nodeLookup, selected]);

  useEffect(() => {
    setAiSummary("");
    setAiError("");
  }, [
    affected,
    inspected,
    protocolEdges,
    protocolQuery,
    queryMode,
    rootCauses,
    selected,
    systemTypeQuery,
    typedSystems
  ]);

  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;

    const handleNodeTap = event => {
      const id = event.target.data("id");
      if (typeof id !== "string") return;
      setSelected(id);
      inspectNode(id);
    };
    const handleEdgeTap = event => {
      const source = event.target.data("source");
      const target = event.target.data("target");
      if (typeof source !== "string" || typeof target !== "string") return;
      inspectEdge(source, target);
    };
    const handleCanvasTap = event => {
      if (event.target === cy) {
        clearInspection();
      }
    };

    cy.off("tap", "node", handleNodeTap);
    cy.off("tap", "edge", handleEdgeTap);
    cy.off("tap", handleCanvasTap);
    cy.on("tap", "node", handleNodeTap);
    cy.on("tap", "edge", handleEdgeTap);
    cy.on("tap", handleCanvasTap);

    return () => {
      cy.off("tap", "node", handleNodeTap);
      cy.off("tap", "edge", handleEdgeTap);
      cy.off("tap", handleCanvasTap);
    };
  }, [clearInspection, inspectEdge, inspectNode]);

  return {
    dashboardProps: { graph, activeMatchCount, selected },
    graphWorkspaceProps: {
      graph,
      elements,
      stylesheet,
      cyRef,
      fitSelected,
      resetView,
      resetGraphState,
      inspected,
      queryMode,
      selected,
      loading,
      affected,
      rootCauses,
      protocolQuery,
      protocolEdges,
      systemTypeQuery,
      typedSystems,
      selectedResultsLabel,
      onExplain: handleExplainResults,
      aiSummary,
      aiLoading,
      aiError,
      activeMatchCount,
      error
    },
    applyChatGraphAction,
    refreshAll
  };
}
