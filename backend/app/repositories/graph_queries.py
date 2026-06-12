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
UPSERT_DEPENDENCY_ROW_QUERY = """
  MERGE (source:System {systemId: $sourceSystemId})
  FOREACH (_ IN CASE WHEN $sourceSystemType <> "" THEN [1] ELSE [] END |
    SET source.systemType = $sourceSystemType
  )
  MERGE (target:System {systemId: $targetSystemId})
  FOREACH (_ IN CASE WHEN $targetSystemType <> "" THEN [1] ELSE [] END |
    SET target.systemType = $targetSystemType
  )
  MERGE (source)-[r:AFFECTS]->(target)
  SET
    r.label = 'affected',
    r.protocol = $protocol,
    r.propagate = $propagate
  RETURN
    source.systemId AS sourceSystemId,
    target.systemId AS targetSystemId,
    coalesce(source.systemType, "") AS sourceSystemType,
    coalesce(target.systemType, "") AS targetSystemType,
    coalesce(r.protocol, "AFFECTS") AS protocol,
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
    replace(replace(replace(toLower(coalesce(s.systemId, "")), "-", ""), "_", ""), " ", "") AS idCompact
  WITH
    s,
    (
      CASE WHEN idLower = $queryLower THEN 120 ELSE 0 END +
      CASE WHEN idCompact = $queryCompact THEN 100 ELSE 0 END +
      CASE WHEN idLower CONTAINS $queryLower OR $queryLower CONTAINS idLower THEN 55 ELSE 0 END +
      CASE WHEN idCompact CONTAINS $queryCompact OR $queryCompact CONTAINS idCompact THEN 45 ELSE 0 END +
      reduce(
        score = 0,
        token IN $queryTokens |
          score + CASE WHEN token <> "" AND idLower CONTAINS token THEN 8 ELSE 0 END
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
    coalesce(r.protocol, r.protocal, "AFFECTS") AS protocol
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
    properties(s) AS properties
  ORDER BY systemType, systemId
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
    coalesce(r.propagate, true) AS propagate,
    properties(r) AS properties
  ORDER BY from, to
"""
