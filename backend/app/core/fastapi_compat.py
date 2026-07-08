"""Compatibility patches for FastAPI and Starlette version differences."""

import inspect
from functools import wraps
from typing import Any


def patch_starlette_router_lifespan_kwargs() -> None:
    """Allow older FastAPI code paths to pass lifespan kwargs to newer Starlette."""

    try:
        from starlette.routing import Router
    except ImportError:
        return

    if "on_startup" in inspect.signature(Router.__init__).parameters:
        return
    if getattr(Router.__init__, "_htx_lifespan_kwargs_patch", False):
        return

    original_init = Router.__init__

    @wraps(original_init)
    def compatible_init(self: Any, *args: Any, **kwargs: Any) -> None:
        kwargs.pop("on_startup", None)
        kwargs.pop("on_shutdown", None)
        original_init(self, *args, **kwargs)
        self.on_startup = getattr(self, "on_startup", [])
        self.on_shutdown = getattr(self, "on_shutdown", [])

    compatible_init._htx_lifespan_kwargs_patch = True
    Router.__init__ = compatible_init
