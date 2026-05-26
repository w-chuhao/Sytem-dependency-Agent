from typing import Any, Protocol

from .graph_agent_context import GraphAgentRunContext, get_current_run_context
from .graph_agent_schemas import ProtocolArgs, ResolveSystemReferenceArgs, SystemIdArgs, SystemTypeArgs


class GraphToolProvider(Protocol):
    def build_tools(self, context: GraphAgentRunContext | None = None) -> list[Any]:
        """Build LangChain-compatible tools."""


class DependencyGraphToolProvider:
    def build_tools(self, context: GraphAgentRunContext | None = None) -> list[Any]:
        try:
            from langchain_core.tools import StructuredTool
        except ImportError as error:
            raise RuntimeError("langchain is not installed.") from error

        def get_context() -> GraphAgentRunContext:
            current = context or get_current_run_context()
            if current is None:
                raise RuntimeError("Graph agent tool context is not available.")
            return current

        def resolve_system_reference(rawSystemId: str) -> dict[str, Any]:
            context = get_context()
            return context.resolver.resolve(context.question, rawSystemId.strip())

        def get_system_by_id(systemId: str) -> dict[str, Any] | None:
            context = get_context()
            return context.graph_service.get_system_by_id(systemId.strip())

        def list_systems() -> list[str]:
            context = get_context()
            return context.graph_service.list_systems()

        def count_systems() -> dict[str, Any]:
            context = get_context()
            systems = context.graph_service.list_systems()
            return {"count": len(systems), "label": "systems"}

        def list_system_types() -> list[str]:
            context = get_context()
            return context.graph_service.list_system_types()

        def list_protocols() -> list[str]:
            context = get_context()
            return context.graph_service.list_protocols()

        def get_edges_by_protocol(protocol: str) -> list[dict[str, Any]]:
            context = get_context()
            return context.graph_service.list_edges_by_protocol(protocol.strip())

        def get_systems_by_type(systemType: str) -> list[str]:
            context = get_context()
            return context.graph_service.list_systems_by_type(systemType.strip())

        def get_downstream_graph(systemId: str) -> dict[str, Any]:
            context = get_context()
            return context.graph_service.get_downstream_graph(systemId.strip())

        def list_affected_systems(systemId: str) -> list[str]:
            context = get_context()
            return context.graph_service.list_affected_systems(systemId.strip())

        def list_root_causes(systemId: str) -> list[dict[str, Any]]:
            context = get_context()
            return context.graph_service.list_root_causes(systemId.strip())

        def get_full_graph() -> dict[str, list[dict[str, Any]]]:
            context = get_context()
            return context.graph_service.get_full_graph()

        return [
            StructuredTool.from_function(
                resolve_system_reference,
                name="resolveSystemReference",
                description="Resolve an approximate system or node name to a stored systemId.",
                args_schema=ResolveSystemReferenceArgs,
            ),
            StructuredTool.from_function(
                get_system_by_id,
                name="getSystemById",
                description="Get one stored system by exact resolved systemId, including available node properties such as systemType.",
                args_schema=SystemIdArgs,
            ),
            StructuredTool.from_function(
                list_systems,
                name="listSystems",
                description="List all stored systemIds. Use this as a broad inventory tool or as input to getSystemById when no narrower metadata tool exists.",
            ),
            StructuredTool.from_function(
                count_systems,
                name="countSystems",
                description="Count how many systems exist in the graph.",
            ),
            StructuredTool.from_function(
                list_system_types,
                name="listSystemTypes",
                description="List distinct system types in the graph.",
            ),
            StructuredTool.from_function(
                list_protocols,
                name="listProtocols",
                description="List distinct relationship protocols used by AFFECTS edges.",
            ),
            StructuredTool.from_function(
                get_edges_by_protocol,
                name="getEdgesByProtocol",
                description="List direct dependency edges for one protocol.",
                args_schema=ProtocolArgs,
            ),
            StructuredTool.from_function(
                get_systems_by_type,
                name="getSystemsByType",
                description="List systems that match one system type.",
                args_schema=SystemTypeArgs,
            ),
            StructuredTool.from_function(
                get_downstream_graph,
                name="getDownstreamGraph",
                description="Get the direct downstream graph for one system.",
                args_schema=SystemIdArgs,
            ),
            StructuredTool.from_function(
                list_affected_systems,
                name="listAffectedSystems",
                description="List downstream systems affected if one system is down.",
                args_schema=SystemIdArgs,
            ),
            StructuredTool.from_function(
                list_root_causes,
                name="listRootCauses",
                description="List upstream root-cause candidates for one system.",
                args_schema=SystemIdArgs,
            ),
            StructuredTool.from_function(
                get_full_graph,
                name="getFullGraph",
                description="Return the full graph topology with node and edge properties. Use this as the closest broad read-only tool for graph-wide derived summaries when no exact tool exists.",
            ),
        ]
