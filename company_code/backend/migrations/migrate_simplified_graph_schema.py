"""Audit or apply the simplified Neo4j dependency graph schema."""

import argparse
import json

from backend.app.services.graph import GraphSchemaMigrationService


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="Apply only after the collision audit succeeds.")
    args = parser.parse_args()
    service = GraphSchemaMigrationService()
    result = service.apply() if args.apply else service.inspect()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
