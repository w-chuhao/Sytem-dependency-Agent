"""Fixed Cypher queries owned by the dependency graph repository."""

MERGE_SYSTEM_QUERY = """
  MERGE (source:System {systemId: $systemId})
  SET source.name = $name,
      source.normalizedName = $normalizedName,
      source.systemType = $systemType
  REMOVE source.displayName, source.tier, source.componentKind, source.ownerDomain, source.environment
"""

MERGE_EDGE_QUERY = """
  MATCH (source:System {systemId: $systemId})
  MERGE (target:System {systemId: $targetSystemId})
  MERGE (source)-[r:AFFECTS]->(target)
  SET r.propagate = $propagate,
      r.protocol = $protocol
  REMOVE r.label, r.protocal, r.interactionType, r.impact, r.reason
"""

UPSERT_SYSTEM_NODE_QUERY = """
  MERGE (source:System {systemId: $systemId})
  SET source.name = $name,
      source.normalizedName = $normalizedName,
      source.systemType = $systemType
  REMOVE source.displayName, source.tier, source.componentKind, source.ownerDomain, source.environment
  RETURN source.systemId AS systemId,
         source.name AS name,
         source.normalizedName AS normalizedName,
         source.systemType AS systemType
"""

UPSERT_DEPENDENCY_ROW_QUERY = """
  MATCH (source:System {systemId: $sourceSystemId})
  MATCH (target:System {systemId: $targetSystemId})
  MERGE (source)-[r:AFFECTS]->(target)
  SET r.propagate = $propagate,
      r.protocol = $protocol
  REMOVE r.label, r.protocal, r.interactionType, r.impact, r.reason
  RETURN source.systemId AS sourceSystemId,
         target.systemId AS targetSystemId,
         source.name AS sourceNodeName,
         source.systemType AS sourceNodeType,
         target.name AS targetNodeName,
         target.systemType AS targetNodeType,
         coalesce(r.protocol, '') AS protocol,
         coalesce(r.propagate, true) AS propagate
"""

GET_SYSTEM_BY_ID_QUERY = """
  MATCH (s:System)
  WHERE toLower(s.systemId) = toLower($systemId)
  RETURN s.systemId AS systemId, properties(s) AS properties
"""

GET_SYSTEMS_QUERY = """
  MATCH (s:System)
  RETURN DISTINCT s.systemId AS systemId
  ORDER BY systemId
"""

GET_SYSTEM_RECORDS_QUERY = """
  MATCH (s:System)
  RETURN s.systemId AS systemId,
         coalesce(s.name, s.displayName, s.systemId) AS name,
         coalesce(s.normalizedName, reduce(normalized = '', char IN split(toLower(coalesce(s.name, s.displayName, s.systemId)), '') | normalized + CASE WHEN char =~ '[a-z0-9]' THEN char ELSE '' END)) AS normalizedName,
         coalesce(s.systemType, '') AS systemType
  ORDER BY name, systemId
"""

GET_SYSTEM_TYPES_QUERY = """
  MATCH (s:System)
  RETURN DISTINCT s.systemType AS systemType
  ORDER BY systemType
"""

GET_PROTOCOLS_QUERY = """
  MATCH ()-[:AFFECTS]->()
  RETURN DISTINCT coalesce(nullif(trim(r.protocol), ''), 'AFFECTS') AS protocol
  ORDER BY protocol
"""

GET_SYSTEM_CANDIDATES_QUERY = """
  MATCH (s:System)
  WITH s,
       toLower(coalesce(s.systemId, '')) AS idLower,
       toLower(coalesce(s.name, s.displayName, s.systemId, '')) AS nameLower,
       replace(replace(replace(toLower(coalesce(s.systemId, '')), '-', ''), '_', ''), ' ', '') AS idCompact
  WITH s,
       (CASE WHEN idLower = $queryLower THEN 120 ELSE 0 END +
        CASE WHEN nameLower = $queryLower THEN 110 ELSE 0 END +
        CASE WHEN idCompact = $queryCompact THEN 100 ELSE 0 END +
        CASE WHEN idLower CONTAINS $queryLower OR $queryLower CONTAINS idLower THEN 55 ELSE 0 END +
        CASE WHEN nameLower CONTAINS $queryLower OR $queryLower CONTAINS nameLower THEN 50 ELSE 0 END +
        CASE WHEN idCompact CONTAINS $queryCompact OR $queryCompact CONTAINS idCompact THEN 45 ELSE 0 END +
        reduce(score = 0, token IN $queryTokens |
          score + CASE WHEN token <> '' AND (idLower CONTAINS token OR nameLower CONTAINS token) THEN 8 ELSE 0 END)) AS score
  WHERE score > 0
  RETURN s.systemId AS systemId, score
  ORDER BY score DESC, systemId
  LIMIT $limit
"""

GET_EDGES_BY_PROTOCOL_QUERY = """
  MATCH (a:System)-[r:AFFECTS]->(b:System)
  WHERE toLower(coalesce(nullif(trim(r.protocol), ''), 'AFFECTS')) = toLower($protocol)
  RETURN a.systemId AS fromSystem,
         b.systemId AS toSystem,
         coalesce(nullif(trim(r.protocol), ''), 'AFFECTS') AS protocol,
         '' AS interactionType,
         '' AS impact,
         coalesce(r.propagate, true) AS propagate,
         '' AS reason,
         properties(r) AS properties
  ORDER BY fromSystem, toSystem
"""

GET_SYSTEMS_BY_TYPE_QUERY = """
  MATCH (a:System)
  WHERE toLower(a.systemType) = toLower($systemType)
  RETURN DISTINCT a.systemId AS systemId
  ORDER BY systemId
"""

GET_SYSTEMS_BY_IDS_QUERY = """
  UNWIND $systemIds AS requestedSystemId
  MATCH (s:System)
  WHERE toLower(s.systemId) = toLower(requestedSystemId)
  RETURN DISTINCT s.systemId AS systemId,
         coalesce(s.systemType, 'Unknown') AS systemType,
         coalesce(s.name, s.displayName, s.systemId) AS name,
         properties(s) AS properties
  ORDER BY systemType, name, systemId
"""

GET_DOWNSTREAM_QUERY = """
  MATCH p = (failed:System)-[:AFFECTS]->(affected:System)
  WHERE toLower(failed.systemId) = toLower($id)
  RETURN p
"""

GET_AFFECTED_QUERY = """
  MATCH (failed:System)-[r:AFFECTS*1..]->(affected:System)
  WHERE toLower(failed.systemId) = toLower($id)
    AND (size(r) = 1 OR all(rel IN r WHERE coalesce(rel.propagate, true) = true))
  RETURN DISTINCT affected.systemId AS systemId
  ORDER BY systemId
"""

GET_ROOT_CAUSES_QUERY = """
  MATCH p = (candidate:System)-[rels:AFFECTS*1..]->(failed:System)
  WHERE toLower(failed.systemId) = toLower($id)
    AND (size(rels) = 1 OR all(rel IN rels WHERE coalesce(rel.propagate, true) = true))
  RETURN candidate.systemId AS systemId, min(length(p)) AS minHops
  ORDER BY minHops, systemId
"""

GET_FULL_NODES_QUERY = """
  MATCH (s:System)
  RETURN DISTINCT s.systemId AS id, properties(s) AS properties
  ORDER BY id
"""

GET_FULL_EDGES_QUERY = """
  MATCH (a:System)-[r:AFFECTS]->(b:System)
  RETURN DISTINCT a.systemId AS from,
         b.systemId AS to,
         coalesce(nullif(trim(r.protocol), ''), 'AFFECTS') AS protocol,
         null AS protocal,
         '' AS interactionType,
         '' AS impact,
         coalesce(r.propagate, true) AS propagate,
         '' AS reason,
         properties(r) AS properties
  ORDER BY from, to
"""

INSPECT_SIMPLIFIED_SCHEMA_QUERY = """
  MATCH (s:System)
  WITH s, coalesce(s.name, s.displayName, s.systemId) AS candidateName
  RETURN s.systemId AS systemId,
         candidateName AS name,
         reduce(normalized = '', char IN split(toLower(candidateName), '') | normalized + CASE WHEN char =~ '[a-z0-9]' THEN char ELSE '' END) AS normalizedName,
         coalesce(s.systemType, '') AS systemType
  ORDER BY normalizedName, systemId
"""

APPLY_SIMPLIFIED_SCHEMA_QUERY = """
  MATCH (s:System)
  SET s.name = coalesce(s.name, s.displayName, s.systemId),
      s.normalizedName = reduce(normalized = '', char IN split(toLower(coalesce(s.name, s.displayName, s.systemId)), '') | normalized + CASE WHEN char =~ '[a-z0-9]' THEN char ELSE '' END)
  REMOVE s.displayName, s.tier, s.componentKind, s.ownerDomain, s.environment
  WITH count(s) AS nodeCount
  OPTIONAL MATCH ()-[r:AFFECTS]->()
  SET r.propagate = coalesce(r.propagate, true)
  REMOVE r.label, r.protocal, r.interactionType, r.impact, r.reason
  RETURN nodeCount, count(r) AS relationshipCount
"""

CREATE_NORMALIZED_NAME_CONSTRAINT_QUERY = """
  CREATE CONSTRAINT system_normalized_name_unique IF NOT EXISTS
  FOR (s:System) REQUIRE s.normalizedName IS UNIQUE
"""
