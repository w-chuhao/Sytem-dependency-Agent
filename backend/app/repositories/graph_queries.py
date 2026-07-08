"""Repository logic for graph queries."""

MERGE_SYSTEM_QUERY = """
  MERGE (source:System {systemId: $systemId})
  SET source.systemType = $systemType
"""

MERGE_EDGE_QUERY = """
  MATCH (source:System {systemId: $systemId})
  MERGE (target:System {systemId: $targetSystemId})
  MERGE (source)-[r:AFFECTS]->(target)
  SET
    r.label = 'affected',
    r.protocol = $protocol,
    r.propagate = $propagate
"""

# Persists one imported dependency row as graph structure.
# The CSV import stores System nodes and AFFECTS edges directly in Neo4j; it
# does not create text chunks, embeddings, or vector-search records.
UPSERT_SYSTEM_NODE_QUERY = """
  MERGE (source:System {systemId: $sourceSystemId})
  REMOVE source.environment
  FOREACH (_ IN CASE WHEN $sourceDisplayName <> "" THEN [1] ELSE [] END |
    SET source.displayName = $sourceDisplayName
  )
  FOREACH (_ IN CASE WHEN $sourceSystemType <> "" THEN [1] ELSE [] END |
    SET source.systemType = $sourceSystemType
  )
  FOREACH (_ IN CASE WHEN $sourceTier <> "" THEN [1] ELSE [] END |
    SET source.tier = $sourceTier
  )
  FOREACH (_ IN CASE WHEN $sourceComponentKind <> "" THEN [1] ELSE [] END |
    SET source.componentKind = $sourceComponentKind
  )
  FOREACH (_ IN CASE WHEN $sourceOwnerDomain <> "" THEN [1] ELSE [] END |
    SET source.ownerDomain = $sourceOwnerDomain
  )
  RETURN
    source.systemId AS sourceSystemId,
    coalesce(source.displayName, "") AS sourceDisplayName,
    coalesce(source.systemType, "") AS sourceSystemType,
    coalesce(source.tier, "") AS sourceTier,
    coalesce(source.componentKind, "") AS sourceComponentKind,
    coalesce(source.ownerDomain, "") AS sourceOwnerDomain
"""

UPSERT_DEPENDENCY_ROW_QUERY = """
  MERGE (source:System {systemId: $sourceSystemId})
  REMOVE source.environment
  FOREACH (_ IN CASE WHEN $sourceDisplayName <> "" THEN [1] ELSE [] END |
    SET source.displayName = $sourceDisplayName
  )
  FOREACH (_ IN CASE WHEN $sourceSystemType <> "" THEN [1] ELSE [] END |
    SET source.systemType = $sourceSystemType
  )
  FOREACH (_ IN CASE WHEN $sourceTier <> "" THEN [1] ELSE [] END |
    SET source.tier = $sourceTier
  )
  FOREACH (_ IN CASE WHEN $sourceComponentKind <> "" THEN [1] ELSE [] END |
    SET source.componentKind = $sourceComponentKind
  )
  FOREACH (_ IN CASE WHEN $sourceOwnerDomain <> "" THEN [1] ELSE [] END |
    SET source.ownerDomain = $sourceOwnerDomain
  )
  MATCH (target:System {systemId: $targetSystemId})
  MERGE (source)-[r:AFFECTS]->(target)
  SET
    r.label = 'affected',
    r.protocol = $protocol,
    r.propagate = $propagate
  FOREACH (_ IN CASE WHEN $interactionType <> "" THEN [1] ELSE [] END |
    SET r.interactionType = $interactionType
  )
  FOREACH (_ IN CASE WHEN $impact <> "" THEN [1] ELSE [] END |
    SET r.impact = $impact
  )
  FOREACH (_ IN CASE WHEN $reason <> "" THEN [1] ELSE [] END |
    SET r.reason = $reason
  )
  RETURN
    source.systemId AS sourceSystemId,
    target.systemId AS targetSystemId,
    coalesce(source.displayName, "") AS sourceDisplayName,
    coalesce(source.systemType, "") AS sourceSystemType,
    coalesce(source.tier, "") AS sourceTier,
    coalesce(source.componentKind, "") AS sourceComponentKind,
    coalesce(source.ownerDomain, "") AS sourceOwnerDomain,
    coalesce(r.protocol, "AFFECTS") AS protocol,
    coalesce(r.interactionType, "") AS interactionType,
    coalesce(r.impact, "") AS impact,
    coalesce(r.propagate, true) AS propagate,
    coalesce(r.reason, "") AS reason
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

GET_SYSTEM_TYPES_QUERY = """
  MATCH (s:System)
  RETURN DISTINCT s.systemType AS systemType
  ORDER BY systemType
"""

GET_PROTOCOLS_QUERY = """
  MATCH ()-[r:AFFECTS]->()
  RETURN DISTINCT coalesce(r.protocol, r.protocal, "AFFECTS") AS protocol
  ORDER BY protocol
"""

GET_SYSTEM_CANDIDATES_QUERY = """
  MATCH (s:System)
  WITH
    s,
    toLower(coalesce(s.systemId, "")) AS idLower,
    toLower(coalesce(s.displayName, "")) AS nameLower,
    replace(replace(replace(toLower(coalesce(s.systemId, "")), "-", ""), "_", ""), " ", "") AS idCompact
  WITH
    s,
    (
      CASE WHEN idLower = $queryLower THEN 120 ELSE 0 END +
      CASE WHEN nameLower = $queryLower THEN 110 ELSE 0 END +
      CASE WHEN idCompact = $queryCompact THEN 100 ELSE 0 END +
      CASE WHEN idLower CONTAINS $queryLower OR $queryLower CONTAINS idLower THEN 55 ELSE 0 END +
      CASE WHEN nameLower CONTAINS $queryLower OR $queryLower CONTAINS nameLower THEN 50 ELSE 0 END +
      CASE WHEN idCompact CONTAINS $queryCompact OR $queryCompact CONTAINS idCompact THEN 45 ELSE 0 END +
      reduce(
        score = 0,
        token IN $queryTokens |
          score + CASE
            WHEN token <> "" AND (idLower CONTAINS token OR nameLower CONTAINS token)
            THEN 8
            ELSE 0
          END
      )
    ) AS score
  WHERE score > 0
  RETURN s.systemId AS systemId, score
  ORDER BY score DESC, systemId
  LIMIT $limit
"""

GET_EDGES_BY_PROTOCOL_QUERY = """
  MATCH (a:System)-[r:AFFECTS]->(b:System)
  WHERE toLower(coalesce(r.protocol, r.protocal, "")) = toLower($protocol)
  RETURN
    a.systemId AS fromSystem,
    b.systemId AS toSystem,
    coalesce(r.protocol, r.protocal, "AFFECTS") AS protocol,
    coalesce(r.interactionType, "") AS interactionType,
    coalesce(r.impact, "") AS impact,
    coalesce(r.propagate, true) AS propagate,
    coalesce(r.reason, "") AS reason,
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
  RETURN DISTINCT
    s.systemId AS systemId,
    coalesce(s.systemType, "Unknown") AS systemType,
    coalesce(s.tier, "Unknown") AS tier,
    coalesce(s.componentKind, "Unknown") AS componentKind,
    coalesce(s.ownerDomain, "Unknown") AS ownerDomain,
    properties(s) AS properties
  ORDER BY systemType, tier, componentKind, ownerDomain, systemId
"""

GET_DOWNSTREAM_QUERY = """
  MATCH p = (failed:System)-[:AFFECTS]->(affected:System)
  WHERE toLower(failed.systemId) = toLower($id)
  RETURN p
"""

GET_AFFECTED_QUERY = """
  MATCH (failed:System)-[r:AFFECTS*1..]->(affected:System)
  WHERE toLower(failed.systemId) = toLower($id)
    AND (
      size(r) = 1
      OR all(rel IN r WHERE coalesce(rel.propagate, true) = true)
    )
  RETURN DISTINCT affected.systemId AS systemId
  ORDER BY systemId
"""

GET_ROOT_CAUSES_QUERY = """
  MATCH p = (candidate:System)-[rels:AFFECTS*1..]->(failed:System)
  WHERE toLower(failed.systemId) = toLower($id)
    AND (
      size(rels) = 1
      OR all(rel IN rels WHERE coalesce(rel.propagate, true) = true)
    )
  RETURN
    candidate.systemId AS systemId,
    min(length(p)) AS minHops
  ORDER BY minHops, systemId
"""

GET_FULL_NODES_QUERY = """
  MATCH (s:System)
  RETURN DISTINCT
    s.systemId AS id,
    properties(s) AS properties
  ORDER BY id
"""

GET_FULL_EDGES_QUERY = """
  MATCH (a:System)-[r:AFFECTS]->(b:System)
  RETURN DISTINCT
    a.systemId AS from,
    b.systemId AS to,
    coalesce(r.protocol, r.protocal, "AFFECTS") AS protocol,
    r.protocal AS protocal,
    coalesce(r.interactionType, "") AS interactionType,
    coalesce(r.impact, "") AS impact,
    coalesce(r.propagate, true) AS propagate,
    coalesce(r.reason, "") AS reason,
    properties(r) AS properties
  ORDER BY from, to
"""