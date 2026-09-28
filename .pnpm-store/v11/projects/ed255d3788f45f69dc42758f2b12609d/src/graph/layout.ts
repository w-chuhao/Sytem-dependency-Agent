/**
 * Provides deterministic Cytoscape layouts for the dependency graph.
 */
import type { DependencyGraph } from "./types.js";

export type GraphPosition = {
  x: number;
  y: number;
};

type ClusterAssignment = {
  hubIds: string[];
  exclusiveMembers: Map<string, string[]>;
  sharedMembers: Map<string, string[]>;
  unclusteredIds: string[];
};

const MIN_HUB_DEGREE = 3;
const MIN_CLUSTER_RADIUS = 150;
const SATELLITE_GAP = 190;
const SATELLITE_ARC = 1.45;
// The largest rendered node is 106px wide.  This leaves a visible buffer
// between nodes even when a clustered position falls near another cluster.
const MIN_NODE_CENTRE_DISTANCE = 142;
const COLLISION_RESOLUTION_PASSES = 24;

/**
 * Returns the number of relationships touching each system.
 */
export function getNodeDegrees(graph: DependencyGraph) {
  const degrees = new Map(graph.nodes.map(node => [node.id, 0]));

  for (const edge of graph.edges) {
    degrees.set(edge.from, (degrees.get(edge.from) || 0) + 1);
    degrees.set(edge.to, (degrees.get(edge.to) || 0) + 1);
  }

  return degrees;
}

/**
 * Finds unusually connected systems without hard-coding a number of hubs.
 */
export function getHubNodeIds(graph: DependencyGraph) {
  const degrees = getNodeDegrees(graph);
  const sortedDegrees = [...degrees.values()].sort((left, right) => left - right);
  if (!sortedDegrees.length) return [];

  const upperQuartile = sortedDegrees[Math.floor((sortedDegrees.length - 1) * 0.75)] || 0;
  const threshold = Math.max(MIN_HUB_DEGREE, upperQuartile);
  const hubIds = [...degrees.entries()]
    .filter(([, degree]) => degree >= threshold)
    .sort((left, right) => right[1] - left[1] || left[0].localeCompare(right[0]))
    .map(([id]) => id);

  // If nearly every system qualifies, there is no meaningful hub hierarchy.
  return hubIds.length >= Math.max(3, graph.nodes.length - 1) ? [] : hubIds;
}

/**
 * Classifies direct neighbours as exclusive, shared, or unclustered members.
 */
export function assignClusterMembers(graph: DependencyGraph, hubIds = getHubNodeIds(graph)): ClusterAssignment {
  const hubSet = new Set(hubIds);
  const connectedHubs = new Map(graph.nodes.map(node => [node.id, new Set<string>()]));

  for (const edge of graph.edges) {
    if (hubSet.has(edge.from) && !hubSet.has(edge.to)) connectedHubs.get(edge.to)?.add(edge.from);
    if (hubSet.has(edge.to) && !hubSet.has(edge.from)) connectedHubs.get(edge.from)?.add(edge.to);
  }

  const exclusiveMembers = new Map(hubIds.map(id => [id, [] as string[]]));
  const sharedMembers = new Map<string, string[]>();
  const unclusteredIds: string[] = [];

  for (const node of graph.nodes) {
    if (hubSet.has(node.id)) continue;
    const owners = [...(connectedHubs.get(node.id) || [])].sort();
    if (owners.length === 1) {
      exclusiveMembers.get(owners[0])?.push(node.id);
    } else if (owners.length > 1) {
      sharedMembers.set(node.id, owners);
    } else {
      unclusteredIds.push(node.id);
    }
  }

  exclusiveMembers.forEach(members => members.sort());
  return { hubIds, exclusiveMembers, sharedMembers, unclusteredIds: unclusteredIds.sort() };
}

function getClusterRadius(memberCount: number) {
  return Math.max(MIN_CLUSTER_RADIUS, 100 + memberCount * 7);
}

function placeRingMembers(
  positions: Map<string, GraphPosition>,
  memberIds: string[],
  centre: GraphPosition,
  startAngle = -Math.PI / 2,
  sweep = Math.PI * 2
) {
  const radius = getClusterRadius(memberIds.length);
  memberIds.forEach((id, index) => {
    const angle = startAngle + (sweep * index) / Math.max(1, memberIds.length);
    positions.set(id, {
      x: centre.x + Math.cos(angle) * radius,
      y: centre.y + Math.sin(angle) * radius
    });
  });
}

/**
 * Separates preset positions whose node bodies would overlap.  The clustered
 * layout has deliberately placed hubs and rings, so this only makes the
 * smallest necessary adjustment instead of replacing the hierarchy with a
 * force-directed layout.
 */
export function separateOverlappingPositions(
  positions: Map<string, GraphPosition>,
  fixedIds: ReadonlySet<string> = new Set()
) {
  const resolved = new Map(
    [...positions.entries()].map(([id, position]) => [id, { ...position }])
  );
  const ids = [...resolved.keys()].sort();

  for (let pass = 0; pass < COLLISION_RESOLUTION_PASSES; pass += 1) {
    let moved = false;

    for (let leftIndex = 0; leftIndex < ids.length; leftIndex += 1) {
      for (let rightIndex = leftIndex + 1; rightIndex < ids.length; rightIndex += 1) {
        const left = resolved.get(ids[leftIndex]);
        const right = resolved.get(ids[rightIndex]);
        if (!left || !right) continue;

        const dx = right.x - left.x;
        const dy = right.y - left.y;
        const distance = Math.hypot(dx, dy);
        if (distance >= MIN_NODE_CENTRE_DISTANCE) continue;

        // Identical initial positions can occur for shared-cluster members.
        const angle = distance === 0
          ? ((leftIndex + rightIndex) * 2.399963229728653)
          : Math.atan2(dy, dx);
        const overlap = MIN_NODE_CENTRE_DISTANCE - distance;
        const leftIsFixed = fixedIds.has(ids[leftIndex]);
        const rightIsFixed = fixedIds.has(ids[rightIndex]);
        const leftShift = rightIsFixed ? overlap : leftIsFixed ? 0 : overlap / 2;
        const rightShift = leftIsFixed ? overlap : rightIsFixed ? 0 : overlap / 2;
        left.x -= Math.cos(angle) * leftShift;
        left.y -= Math.sin(angle) * leftShift;
        right.x += Math.cos(angle) * rightShift;
        right.y += Math.sin(angle) * rightShift;
        moved = true;
      }
    }

    if (!moved) break;
  }

  return resolved;
}

/**
 * Calculates preset positions for a readable multi-hub overview.
 */
export function buildClusteredPositions(graph: DependencyGraph) {
  const assignment = assignClusterMembers(graph);
  if (!assignment.hubIds.length) return new Map<string, GraphPosition>();

  const positions = new Map<string, GraphPosition>();
  const centres = new Map<string, GraphPosition>();
  const [primaryHubId, ...satelliteHubIds] = assignment.hubIds;
  const primaryCentre = { x: 0, y: 0 };
  const primaryMembers = assignment.exclusiveMembers.get(primaryHubId) || [];
  const primaryRadius = getClusterRadius(primaryMembers.length);

  centres.set(primaryHubId, primaryCentre);
  positions.set(primaryHubId, primaryCentre);
  // Reserve the right side for satellite hubs, keeping the main cluster legible.
  placeRingMembers(positions, primaryMembers, primaryCentre, Math.PI * 0.68, Math.PI * 1.64);

  satelliteHubIds.forEach((hubId, index) => {
    const angle = satelliteHubIds.length === 1
      ? 0
      : -SATELLITE_ARC / 2 + (SATELLITE_ARC * index) / (satelliteHubIds.length - 1);
    const centre = {
      x: Math.cos(angle) * (primaryRadius + SATELLITE_GAP),
      y: Math.sin(angle) * (primaryRadius + SATELLITE_GAP)
    };
    centres.set(hubId, centre);
    positions.set(hubId, centre);
    placeRingMembers(positions, assignment.exclusiveMembers.get(hubId) || [], centre);
  });

  const sharedOffsetCounts = new Map<string, number>();
  for (const [nodeId, ownerIds] of assignment.sharedMembers) {
    const ownerCentres = ownerIds.map(id => centres.get(id)).filter(Boolean) as GraphPosition[];
    const midpoint = ownerCentres.reduce(
      (total, centre) => ({ x: total.x + centre.x, y: total.y + centre.y }),
      { x: 0, y: 0 }
    );
    const key = ownerIds.join("|");
    const offsetIndex = sharedOffsetCounts.get(key) || 0;
    sharedOffsetCounts.set(key, offsetIndex + 1);
    positions.set(nodeId, {
      x: midpoint.x / ownerCentres.length,
      y: midpoint.y / ownerCentres.length + offsetIndex * 42
    });
  }

  if (assignment.unclusteredIds.length) {
    placeRingMembers(
      positions,
      assignment.unclusteredIds,
      { x: -primaryRadius - 160, y: primaryRadius + 120 },
      Math.PI * 0.15,
      Math.PI * 0.8
    );
  }

  // Keep the primary hub as the visual anchor while resolving nearby members.
  return separateOverlappingPositions(positions, new Set([primaryHubId]));
}

/**
 * Returns the fixed clustered Cytoscape layout.
 */
export function buildGraphLayoutOptions() {
  return { name: "preset", fit: true, padding: 80, animate: false };
}
