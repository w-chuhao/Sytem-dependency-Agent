"""Backfill the OpenSearch index from active Postgres evidence."""

from __future__ import annotations

import argparse

from ...core.config import get_settings
from ...repositories.evidence_repository import EvidenceRepository
from .opensearch_trial import OpenSearchEvidenceIndex


def backfill(*, apply: bool = False, repository: EvidenceRepository | None = None,
             index: OpenSearchEvidenceIndex | None = None) -> int:
    """Project active chunks in bounded batches; reruns safely overwrite IDs."""
    repository = repository or EvidenceRepository()
    if apply:
        index = index or OpenSearchEvidenceIndex(get_settings())
        index.ensure_index()
    total = 0
    after_id = None
    while rows := repository.active_chunk_batch(after_id=after_id):
        if apply:
            index.index_chunks(rows)
        total += len(rows)
        after_id = rows[-1]["id"]
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Write active Postgres chunks to the configured OpenSearch index")
    args = parser.parse_args()
    count = backfill(apply=args.apply)
    print(f"{'Indexed' if args.apply else 'Found'} {count} active evidence chunks.")


if __name__ == "__main__":
    main()
