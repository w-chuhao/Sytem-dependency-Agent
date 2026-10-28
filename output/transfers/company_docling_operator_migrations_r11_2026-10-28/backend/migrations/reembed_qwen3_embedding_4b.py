"""Resume-safe re-embedding of stored retrieval text with Qwen3-Embedding-4B."""

import argparse
import sys
from collections.abc import Iterable
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.core.postgres import postgres_connection
from app.services.ai_model import AIEmbeddingClient


TARGETS = (
    ("long_term_memories", "embedding_text"),
    ("long_term_memory_chunks", "chunk_text"),
    ("evidence_chunks", "chunk_text"),
)


def _rows(table: str, text_column: str, batch_size: int) -> list[dict]:
    with postgres_connection() as connection:
        result = connection.execute(
            f"SELECT id, {text_column} AS text FROM {table} WHERE embedding IS NULL ORDER BY id LIMIT %s",
            (batch_size,),
        ).fetchall()
    return [dict(row) for row in result]


def _update(table: str, row_id: object, embedding: list[float], model: str) -> None:
    vector = "[" + ",".join(str(float(value)) for value in embedding) + "]"
    with postgres_connection() as connection:
        connection.execute(
            f"UPDATE {table} SET embedding = %s::halfvec, embedding_provider = 'ai', embedding_model = %s, embedding_updated_at = now() WHERE id = %s",
            (vector, model, row_id),
        )


def _process(targets: Iterable[tuple[str, str]], batch_size: int) -> None:
    settings = get_settings()
    if settings.ai_embedding_dimensions != 2560:
        raise RuntimeError("Set AI_EMBEDDING_DIMENSIONS=2560 before re-embedding.")
    client = AIEmbeddingClient()
    for table, text_column in targets:
        processed = 0
        while rows := _rows(table, text_column, batch_size):
            for row in rows:
                embedding = client.embed_text(str(row["text"] or ""), f"Qwen3 re-embed {table}")
                if len(embedding) != 2560:
                    raise RuntimeError(f"{table} returned {len(embedding)} dimensions; expected 2560.")
                _update(table, row["id"], embedding, settings.ai_embedding_model)
                processed += 1
                print(f"re-embedded {table} row {row['id']}")
        print(f"completed {table}: {processed} rows")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=25)
    parser.add_argument("--table", choices=[name for name, _ in TARGETS], action="append")
    args = parser.parse_args()
    if args.batch_size < 1:
        raise ValueError("--batch-size must be positive.")
    selected = tuple(item for item in TARGETS if not args.table or item[0] in args.table)
    _process(selected, args.batch_size)


if __name__ == "__main__":
    main()
