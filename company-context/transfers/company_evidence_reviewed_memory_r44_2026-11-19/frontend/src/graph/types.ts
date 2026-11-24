/**
 * Defines graph visualization helpers for types.
 */
export type GraphProperties = Record<string, unknown>;

export type GraphNode = {
  id: string;
  properties?: GraphProperties;
};

export type GraphEdge = {
  from: string;
  to: string;
  protocol?: string;
  propagate?: boolean;
  properties?: GraphProperties;
};

export type DependencyGraph = {
  nodes: GraphNode[];
  edges: GraphEdge[];
};

export type RootCauseResult = {
  systemId: string;
  minHops?: number;
};

export type ProtocolEdgeResult = {
  fromSystem?: string;
  toSystem?: string;
  from?: string;
  to?: string;
  protocol?: string;
  interactionType?: string;
  impact?: string;
  propagate?: boolean;
  reason?: string;
};

export type GraphInspection = {
  type: "node" | "edge";
  title: string;
  properties: GraphProperties;
};

export type ChatToolTraceItem = {
  tool?: string;
  args?: Record<string, unknown>;
  result?: {
    status?: string;
  };
};

export type LongTermMemoryJobReference = {
  type?: "long_term_memory_job";
  jobId?: string;
  status?: string;
  stage?: string;
  memoryType?: string;
  title?: string;
  summary?: string;
  systemIds?: string[];
};

export type MemoryWriteResult = {
  type?: "long_term_memory";
  accepted?: boolean;
  reason?: string;
  memoryType?: string;
  title?: string;
  jobId?: string;
  status?: string;
  stage?: string;
  systemIds?: string[];
};

export type GraphChatResult = {
  answer?: string;
  data?: unknown;
  intent?: string | null;
  message?: string;
  memoryReferences?: LongTermMemoryJobReference[];
  memoryWriteResults?: MemoryWriteResult[];
  params?: Record<string, unknown>;
  sessionId?: string;
  toolTrace?: ChatToolTraceItem[];
  verification?: {
    status?: string;
    issues?: string[];
    confidence?: number;
  };
  aiExplanation?: string;
  followUpSuggestions?: string[];
};

export type ChatHistoryItem = {
  role: "user" | "assistant";
  message?: string;
  answer?: string;
  intent?: string | null;
  params?: Record<string, unknown>;
  result?: GraphChatResult;
};

export type ChatSessionSummary = {
  sessionId?: string;
  title?: string;
  updatedAt?: string;
};

export type LongTermMemory = {
  type?: "long_term_memory";
  memoryId?: string;
  memoryType?: string;
  title?: string;
  summary?: string;
  details?: { admission?: {
    version?: string; candidateKind?: string; noveltyRationale?: string; conditions?: string;
    uncertainties?: string; userStatement?: string; reportedOutcome?: string; action?: string;
    sourceEventId?: string; sourceSessionId?: string;
    review?: { approved?: boolean; reviewedBy?: string; reviewedAt?: string };
    cases?: { incidentKey: string; incidentDate?: string; references: { quote?: string; citation?: string; sourceId?: string; chunkId?: string }[] }[];
  } };
  sourceVerification?: { status: string; reason?: string };
  status?: string;
  systemIds?: string[];
  confidence?: number;
  evidenceReferences?: unknown[];
  createdAt?: string;
  updatedAt?: string;
};

export type CsvImportResult = {
  rows: {
    rowNumber?: number;
    issues?: unknown[];
    mapped?: Record<string, unknown>;
  }[];
  editableCsv?: string;
  hasValidationErrors?: boolean;
  importedCount?: number;
  parsedRowCount?: number;
  skippedCount?: number;
};
