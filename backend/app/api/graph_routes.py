"""FastAPI route definitions for graph routes."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..services.graph import GraphService


class EdgeInput(BaseModel):
    """Dependency edge submitted when creating or updating a system."""

    targetSystemId: str = ""
    protocol: str = ""
    propagate: bool | None = None


class CreateSystemRequest(BaseModel):
    """Payload for creating a system and optional relationships."""

    systemId: str = ""
    name: str = ""
    systemType: str = ""
    edges: list[EdgeInput] = Field(default_factory=list)


def get_graph_service() -> GraphService:
    """Build the graph service dependency for graph routes."""

    return GraphService()


router = APIRouter(prefix="/api/graph")


@router.post("/systems", status_code=201)
def create_system(
    request: CreateSystemRequest,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, Any]:
    """Create or update a system and merge any submitted dependency edges."""

    try:
        return service.create_system_with_dependencies(request.model_dump())
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/systems")
def list_systems(service: GraphService = Depends(get_graph_service)) -> dict[str, list[str]]:
    """Return all known system identifiers for selectors and autocomplete."""

    return {"systems": service.list_systems()}


@router.get("/system-records")
def list_system_records(service: GraphService = Depends(get_graph_service)) -> dict[str, list[dict[str, Any]]]:
    """Return stable system IDs with names and types for import selectors."""

    return {"systems": service.list_system_records()}


@router.get("/edges/protocol/{protocol}")
def list_edges_by_protocol(
    protocol: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, list[dict[str, Any]]]:
    """Return graph edges whose protocol matches the requested filter."""

    return {"edges": service.list_edges_by_protocol(protocol)}


@router.get("/systems/type/{system_type}")
def list_systems_by_type(
    system_type: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, list[str]]:
    """Return systems matching the requested system type filter."""

    return {"systems": service.list_systems_by_type(system_type)}


@router.get("/downstream/{system_id}")
def get_downstream_graph(
    system_id: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, Any]:
    """Return a focused downstream graph rooted at the requested system."""

    return service.get_downstream_graph(system_id)


@router.get("/affected/{system_id}")
def list_affected_systems(
    system_id: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, list[str]]:
    """Return systems affected by propagation from the requested failed system."""

    return {"affected": service.list_affected_systems(system_id)}


@router.get("/root-causes/{system_id}")
def list_root_causes(
    system_id: str,
    service: GraphService = Depends(get_graph_service),
) -> dict[str, list[dict[str, Any]]]:
    """Return possible upstream root causes for the requested failed system."""

    return {"rootCauses": service.list_root_causes(system_id)}


@router.get("/full")
def get_full_graph(service: GraphService = Depends(get_graph_service)) -> dict[str, Any]:
    """Return the complete graph projection used by the frontend visualization."""

    return service.get_full_graph()
