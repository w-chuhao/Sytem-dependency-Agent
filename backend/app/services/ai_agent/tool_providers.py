from typing import Any, Protocol, override

from .context import AgentRunContext, get_current_run_context
from .schemas import (
    ProtocolArgs,
    QueryDependencyGraphArgs,
    ResolveSystemReferenceArgs,
    SystemIdsArgs,
    SystemIdArgs,
    SystemTypeArgs,
)


# Defines the interface for data-source-specific LangChain tool providers.
class ToolProvider(Protocol):
    # Builds LangChain-compatible tools for one backend data source.
    def build_tools(self, context: AgentRunContext | None = None) -> list[Any]:
        """Build LangChain-compatible tools for one backend data source."""


# Exposes read-only dependency graph operations as LangChain StructuredTool objects.
class DependencyGraphToolProvider(ToolProvider):
    # Builds the tool list while keeping the public tool names stable for prompts and traces.
    @override
    def build_tools(self, context: AgentRunContext | None = None) -> list[Any]:
        try:
            from langchain_core.tools import StructuredTool
        except ImportError as error:
            raise RuntimeError("langchain is not installed.") from error

        def make_tool(function: Any, name: str, description: str, args_schema: Any = None) -> Any:
            kwargs = {
                "name": name,
                "description": description,
            }
            if args_schema is not None:
                kwargs["args_schema"] = args_schema
            return StructuredTool.from_function(function, **kwargs)

        # Gets the active run context for nested tool functions.
        def get_context() -> AgentRunContext:
            current = context or get_current_run_context()
            if current is None:
                raise RuntimeError("Investigation agent tool context is not available.")
            return current

        # Resolves a natural-language or approximate system reference to a stored systemId.
        def resolve_system_reference(rawSystemId: str) -> dict[str, Any]:
            context = get_context()
            return context.resolver.resolve(context.question, rawSystemId.strip())

        # Fetches one system by exact resolved systemId.
        def get_system_by_id(systemId: str) -> dict[str, Any] | None:
            context = get_context()
            return context.graph_service.get_system_by_id(systemId.strip())

        # Lists every stored systemId.
        def list_systems() -> list[str]:
            context = get_context()
            return context.graph_service.list_systems()

        # Counts systems without exposing graph internals to the model.
        def count_systems() -> dict[str, Any]:
            context = get_context()
            systems = context.graph_service.list_systems()
            return {"count": len(systems), "label": "systems"}

        # Lists distinct system types available in graph node properties.
        def list_system_types() -> list[str]:
            context = get_context()
            return context.graph_service.list_system_types()

        # Lists distinct dependency protocols available on AFFECTS edges.
        def list_protocols() -> list[str]:
            context = get_context()
            return context.graph_service.list_protocols()

        # Lists direct dependency edges matching one protocol.
        def get_edges_by_protocol(protocol: str) -> list[dict[str, Any]]:
            context = get_context()
            return context.graph_service.list_edges_by_protocol(protocol.strip())

        # Lists systems that match one stored system type.
        def get_systems_by_type(systemType: str) -> list[str]:
            context = get_context()
            return context.graph_service.list_systems_by_type(systemType.strip())

        # Returns explicit system IDs or falls back to the previous system result set.
        def requested_or_previous_system_ids(context: AgentRunContext, systemIds: list[str] | None = None) -> list[str]:
            requested_system_ids = [str(system_id).strip() for system_id in (systemIds or []) if str(system_id).strip()]
            if not requested_system_ids:
                last_result_set = context.session_state.get("lastResultSet") if isinstance(context.session_state, dict) else {}
                if isinstance(last_result_set, dict):
                    requested_system_ids = [
                        str(system_id).strip()
                        for system_id in last_result_set.get("systemIds", [])
                        if str(system_id).strip()
                    ]
            return requested_system_ids

        # Groups explicit or previous-result systems with one approved graph service method.
        def group_systems(
            systemIds: list[str] | None,
            grouping_method: Any,
        ) -> dict[str, Any]:
            context = get_context()
            requested_system_ids = requested_or_previous_system_ids(context, systemIds)
            if not requested_system_ids:
                return {
                    "groups": [],
                    "count": 0,
                    "missingSystemIds": [],
                    "message": "No previous system result set is available for grouping.",
                }
            return grouping_method(requested_system_ids)

        # Groups explicit or previous-result systems by their stored systemType.
        def group_systems_by_type(systemIds: list[str] | None = None) -> dict[str, Any]:
            context = get_context()
            return group_systems(systemIds, context.graph_service.group_systems_by_type)

        # Groups explicit or previous-result systems by their stored tier.
        def group_systems_by_tier(systemIds: list[str] | None = None) -> dict[str, Any]:
            context = get_context()
            return group_systems(systemIds, context.graph_service.group_systems_by_tier)

        # Groups explicit or previous-result systems by their stored componentKind.
        def group_systems_by_component_kind(systemIds: list[str] | None = None) -> dict[str, Any]:
            context = get_context()
            return group_systems(systemIds, context.graph_service.group_systems_by_component_kind)

        # Groups explicit or previous-result systems by their stored ownerDomain.
        def group_systems_by_owner_domain(systemIds: list[str] | None = None) -> dict[str, Any]:
            context = get_context()
            return group_systems(systemIds, context.graph_service.group_systems_by_owner_domain)

        # Fetches the direct downstream graph for one system.
        def get_downstream_graph(systemId: str) -> dict[str, Any]:
            context = get_context()
            return context.graph_service.get_downstream_graph(systemId.strip())

        # Lists systems affected by one down or degraded system.
        def list_affected_systems(systemId: str) -> list[str]:
            context = get_context()
            return context.graph_service.list_affected_systems(systemId.strip())

        # Lists upstream systems that may be root-cause candidates.
        def list_root_causes(systemId: str) -> list[dict[str, Any]]:
            context = get_context()
            return context.graph_service.list_root_causes(systemId.strip())

        # Returns full topology for broad grounded summaries when no narrow tool exists.
        def get_full_graph() -> dict[str, list[dict[str, Any]]]:
            context = get_context()
            return context.graph_service.get_full_graph()

        # Runs a bounded structured graph query for combined traversal/filter/grouping questions.
        def query_dependency_graph(
            startSystemId: str = "",
            direction: str = "downstream",
            maxDepth: int = 1,
            systemFilters: list[dict[str, Any]] | None = None,
            dependencyFilters: list[dict[str, Any]] | None = None,
            returnShape: str = "graph",
            groupBy: str = "",
            limit: int = 100,
        ) -> dict[str, Any]:
            context = get_context()
            return context.graph_service.query_dependency_graph(
                {
                    "startSystemId": startSystemId,
                    "direction": direction,
                    "maxDepth": maxDepth,
                    "systemFilters": systemFilters or [],
                    "dependencyFilters": dependencyFilters or [],
                    "returnShape": returnShape,
                    "groupBy": groupBy,
                    "limit": limit,
                }
            )

        return [
            # Reference resolution tools.
            make_tool(
                resolve_system_reference,
                name="resolveSystemReference",
                description="Resolve an approximate system or node name to a stored systemId.",
                args_schema=ResolveSystemReferenceArgs,
            ),
            # System inventory and metadata tools.
            make_tool(
                get_system_by_id,
                name="getSystemById",
                description="Get one stored system by exact resolved systemId, including node properties such as displayName, systemType, tier, componentKind, and ownerDomain.",
                args_schema=SystemIdArgs,
            ),
            make_tool(
                list_systems,
                name="listSystems",
                description="List all stored systemIds. Use this as a broad inventory tool or as input to getSystemById when no narrower metadata tool exists.",
            ),
            make_tool(
                count_systems,
                name="countSystems",
                description="Count how many systems exist in the graph.",
            ),
            make_tool(
                list_system_types,
                name="listSystemTypes",
                description="List distinct system types in the graph.",
            ),
            # Relationship protocol and edge tools.
            make_tool(
                list_protocols,
                name="listProtocols",
                description="List distinct relationship protocols used by AFFECTS edges.",
            ),
            make_tool(
                get_edges_by_protocol,
                name="getEdgesByProtocol",
                description="List direct AFFECTS edges for one protocol, including interactionType, impact, propagate, reason, and relationship properties.",
                args_schema=ProtocolArgs,
            ),
            make_tool(
                get_systems_by_type,
                name="getSystemsByType",
                description="List systems that match one system type.",
                args_schema=SystemTypeArgs,
            ),
            make_tool(
                group_systems_by_type,
                name="groupSystemsByType",
                description="Group explicit systemIds, or the previous session result set when systemIds is omitted, by stored systemType. Use for follow-ups like split them by internal and external.",
                args_schema=SystemIdsArgs,
            ),
            make_tool(
                group_systems_by_tier,
                name="groupSystemsByTier",
                description="Group explicit systemIds, or the previous session result set when systemIds is omitted, by stored tier such as web, app, database, queue, external, or customer.",
                args_schema=SystemIdsArgs,
            ),
            make_tool(
                group_systems_by_component_kind,
                name="groupSystemsByComponentKind",
                description="Group explicit systemIds, or the previous session result set when systemIds is omitted, by stored componentKind such as service, postgres, kafka_topic, or external_api.",
                args_schema=SystemIdsArgs,
            ),
            make_tool(
                group_systems_by_owner_domain,
                name="groupSystemsByOwnerDomain",
                description="Group explicit systemIds, or the previous session result set when systemIds is omitted, by stored ownerDomain such as payment, order, inventory, or platform.",
                args_schema=SystemIdsArgs,
            ),
            # Dependency traversal and graph projection tools.
            make_tool(
                get_downstream_graph,
                name="getDownstreamGraph",
                description="Get the direct downstream graph for one system, including node metadata and AFFECTS edge metadata.",
                args_schema=SystemIdArgs,
            ),
            make_tool(
                list_affected_systems,
                name="listAffectedSystems",
                description="List downstream systems affected if one system is down.",
                args_schema=SystemIdArgs,
            ),
            make_tool(
                list_root_causes,
                name="listRootCauses",
                description="List upstream root-cause candidates for one system.",
                args_schema=SystemIdArgs,
            ),
            make_tool(
                get_full_graph,
                name="getFullGraph",
                description="Return the full graph topology with node and edge properties. Use only when the user explicitly asks for the full topology or the UI needs the complete graph.",
            ),
            make_tool(
                query_dependency_graph,
                name="queryDependencyGraph",
                description=(
                    "Run a bounded read-only dependency graph query from structured sections: optional startSystemId, "
                    "direction, maxDepth, allowlisted systemFilters, allowlisted dependencyFilters, returnShape, groupBy, and limit. "
                    "Use this for combined traversal, metadata filtering, grouping, or graph-wide metadata questions when no exact narrow tool exists."
                ),
                args_schema=QueryDependencyGraphArgs,
            ),
        ]
