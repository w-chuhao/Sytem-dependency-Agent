"""Application module for the ingestion pipeline worker."""

from .services.memory.ingestion_pipeline import main


if __name__ == "__main__":
    main()
