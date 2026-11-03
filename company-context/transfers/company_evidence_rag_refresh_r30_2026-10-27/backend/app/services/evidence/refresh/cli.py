"""Explicit preview/apply CLI; imports do not instantiate model or graph clients."""

import argparse
from uuid import UUID


def main(argv=None):
    parser = argparse.ArgumentParser(description="Refresh existing document chunks and OpenSearch without re-uploading.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Read-only plan (the default); no conversion or embedding calls.")
    mode.add_argument("--apply", action="store_true", help="Refresh stale sources and persist resumable checkpoints.")
    parser.add_argument("--scope-id", default="default-team")
    parser.add_argument("--source-id", type=UUID, help="Only refresh this active source in the selected scope.")
    parser.add_argument("--reindex", action="store_true", help="Repair document OpenSearch projection only, using current Postgres chunks.")
    args = parser.parse_args(argv)
    try:
        from ....core.config import get_settings
        from .service import RagRefreshService
        settings = get_settings()
        if not settings.opensearch_url:
            raise ValueError("OPENSEARCH_URL must be configured for this company refresh command.")
        return RagRefreshService(settings).run(scope_id=args.scope_id, source_id=args.source_id,
                                               apply=args.apply, reindex=args.reindex)
    except Exception as error:
        message = str(error) if type(error) in {ValueError, RuntimeError} else type(error).__name__
        print(f"Refresh failed: {message}")
        return 1
