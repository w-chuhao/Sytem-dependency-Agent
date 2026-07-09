"""Application module for the combined memory worker."""

from .services.memory.ingestion.worker import main


if __name__ == "__main__":
    main()
