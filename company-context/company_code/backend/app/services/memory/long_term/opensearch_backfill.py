"""CLI for a repeatable active-memory OpenSearch backfill."""

import argparse

from .search_projection import backfill_memories


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    count = backfill_memories(apply=args.apply)
    print(f"{'Indexed' if args.apply else 'Would index'} {count} active memory chunks.")


if __name__ == "__main__":
    main()
