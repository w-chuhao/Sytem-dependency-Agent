from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..services.graph_service import GraphService


# Describes one dependency edge submitted when creating or updating a system.
class EdgeInput(BaseModel):
    targetSystemId: str = ""
    protocol: str = ""
    propagate: bool | None = None


# Describes the API payload for creating a system and optional relationships.
class CreateSystemRequest(BaseModel):
    systemId: str = ""
    systemType: str = ""
    edges: list[EdgeInput] = Field(default_factory=list)


# Builds the graph service dependency for graph routes.
def get_graph_service() -> GraphService:
    return GraphService()


router = APIRouter(prefix="/api/graph")


# Creates or updates a system and merges any submitted dependency edges.
@router.post("/systems", status_code=201)
def create_system(
    request: CreateSystemRequest,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, Any]:
    try:
        return service.create_system_with_dependencies(request.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


# Returns all known system identifiers for selectors and autocomplete.
@router.get("/systems")
def list_systems(service: GraphService = Depends(get_graph_service)) -> dict[str, list[str]]:
    return {"systems": service.list_systems()}


# Returns graph edges whose protocol matches the requested filter.
@router.get("/edges/protocol/{protocol}")
def list_edges_by_protocol(
    protocol: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, list[dict[str, Any]]]:
    return {"edges": service.list_edges_by_protocol(protocol)}


# Returns systems matching the requested system type filter.
@router.get("/systems/type/{system_type}")
def list_systems_by_type(
    system_type: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, list[str]]:
    return {"systems": service.list_systems_by_type(system_type)}


# Returns a focused downstream graph rooted at the requested system.
@router.get("/downstream/{system_id}")
def get_downstream_graph(
    system_id: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, Any]:
    return service.get_downstream_graph(system_id)


# Returns systems affected by propagation from the requested failed system.
@router.get("/affected/{system_id}")
def list_affected_systems(
    system_id: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, list[str]]:
    return {"affected": service.list_affected_systems(system_id)}


# Returns possible upstream root causes for the requested failed system.
@router.get("/root-causes/{system_id}")
def list_root_causes(
    system_id: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, list[dict[str, Any]]]:
    return {"rootCauses": service.list_root_causes(system_id)}


# Returns the complete graph projection used by the frontend visualization.
@router.get("/full")
def get_full_graph(service: GraphService = Depends(get_graph_service)) -> dict[str, Any]:
    return service.get_full_graph()
