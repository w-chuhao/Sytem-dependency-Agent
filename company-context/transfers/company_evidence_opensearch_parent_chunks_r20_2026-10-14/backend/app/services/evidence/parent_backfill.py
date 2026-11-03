"""Link existing evidence chunks to bounded parents without re-embedding."""

from __future__ import annotations

import argparse

from ...repositories.evidence_repository import EvidenceRepository
from .chunk_hierarchy import EvidenceChunkHierarchy


def backfill(*, apply: bool = False, repository: EvidenceRepository | None = None) -> tuple[int, int]:
    repository = repository or EvidenceRepository()
    source_count = chunk_count = 0
    after_id = None
    while sources := repository.sources_missing_chunk_parents(after_id=after_id):
        for source in sources:
            chunks = repository.chunks_for_hierarchy(source["id"])
            parents = EvidenceChunkHierarchy().build(source["id"], chunks)
            if apply and parents:
                repository.insert_chunk_parents(parents)
                repository.assign_chunk_parents(chunks)
            source_count += 1
            chunk_count += sum(bool(chunk.get("parent_id")) for chunk in chunks)
        after_id = sources[-1]["id"]
    return source_count, chunk_count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Write parent passages and child links")
    args = parser.parse_args()
    sources, chunks = backfill(apply=args.apply)
    print(f"{'Linked' if args.apply else 'Found'} {chunks} content chunks across {sources} active sources.")


if __name__ == "__main__":
    main()
