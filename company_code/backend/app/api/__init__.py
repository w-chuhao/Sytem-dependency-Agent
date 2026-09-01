"""Package marker for api imports."""

from ..core.fastapi_compat import patch_starlette_router_lifespan_kwargs


patch_starlette_router_lifespan_kwargs()