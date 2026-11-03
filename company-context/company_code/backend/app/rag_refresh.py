"""Operator entrypoint for refreshing stored evidence without another upload."""

from .services.evidence.refresh.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
