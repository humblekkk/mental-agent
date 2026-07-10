"""Migrate existing memory embeddings from MySQL to Qdrant.

Usage:
    cd backend
    python -m scripts.migrate_to_qdrant

    # Dry-run first (count only, no upsert):
    python -m scripts.migrate_to_qdrant --dry-run

    # Migrate a specific user:
    python -m scripts.migrate_to_qdrant --user-id 1

    # Migrate in batches:
    python -m scripts.migrate_to_qdrant --batch-size 100
"""

import argparse
import json
import logging
import sys
from datetime import datetime

# Ensure the backend package is importable
sys.path.insert(0, ".")

from app.core.database import SessionLocal
from app.models.memory import Memory
from app.services.embedding_service import embedding_service
from app.services.vector_store import vector_store
from sqlalchemy import select

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("qdrant-migration")


def migrate(dry_run: bool = False, user_id: int | None = None, batch_size: int = 200) -> None:
    """Scan MySQL for memories with embeddings and upsert them to Qdrant."""

    if not vector_store.available:
        logger.error("Qdrant is not available — aborting migration")
        return

    if not embedding_service.available:
        logger.error("Embedding model is not available — aborting migration")
        return

    db = SessionLocal()
    try:
        # Build query for memories with embeddings
        stmt = select(Memory).where(
            Memory.is_deleted.is_(False),
            Memory.embedding.isnot(None),
            Memory.embedding != "",
        )
        if user_id is not None:
            stmt = stmt.where(Memory.user_id == user_id)

        total = 0
        synced = 0
        skipped = 0
        errors = 0

        offset = 0
        while True:
            batch = db.scalars(stmt.limit(batch_size).offset(offset)).all()
            if not batch:
                break

            for mem in batch:
                total += 1
                try:
                    vec = json.loads(mem.embedding)
                    if not isinstance(vec, list) or len(vec) != 384:
                        logger.warning(
                            "Memory %d: invalid embedding (len=%s), re-encoding...",
                            mem.id,
                            len(vec) if isinstance(vec, list) else type(vec).__name__,
                        )
                        vec = embedding_service.encode(mem.content)
                        if vec is None:
                            skipped += 1
                            continue

                    if not dry_run:
                        vector_store.upsert(
                            point_id=mem.id,
                            vector=vec,
                            payload={
                                "user_id": mem.user_id,
                                "type": mem.type,
                                "importance": mem.importance,
                            },
                        )
                    synced += 1
                    logger.debug("  ↳ memory %d → Qdrant (type=%s)", mem.id, mem.type)
                except json.JSONDecodeError:
                    logger.warning("Memory %d: unparseable embedding JSON, re-encoding...", mem.id)
                    vec = embedding_service.encode(mem.content)
                    if vec is None:
                        skipped += 1
                        continue
                    if not dry_run:
                        vector_store.upsert(
                            point_id=mem.id,
                            vector=vec,
                            payload={
                                "user_id": mem.user_id,
                                "type": mem.type,
                                "importance": mem.importance,
                            },
                        )
                    synced += 1
                except Exception as exc:
                    logger.error("Memory %d: upsert failed: %s", mem.id, exc)
                    errors += 1

            offset += batch_size
            if not dry_run:
                logger.info("  Batch complete: %d processed so far", offset)

    finally:
        db.close()

    # Summary
    action = "Would sync" if dry_run else "Synced"
    logger.info("=" * 50)
    logger.info("Migration %s", "DRY-RUN" if dry_run else "COMPLETE")
    logger.info("  Total with embeddings: %d", total)
    logger.info("  %s: %d", action, synced)
    logger.info("  Skipped (no valid embedding): %d", skipped)
    logger.info("  Errors: %d", errors)

    if not dry_run:
        qdrant_count = vector_store.count()
        logger.info("  Qdrant collection size now: %s", qdrant_count)
    logger.info("=" * 50)


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate memory embeddings to Qdrant")
    parser.add_argument("--dry-run", action="store_true", help="Count only, do not upsert")
    parser.add_argument("--user-id", type=int, default=None, help="Migrate a specific user only")
    parser.add_argument("--batch-size", type=int, default=200, help="Batch size for pagination")
    args = parser.parse_args()

    started = datetime.now()
    migrate(dry_run=args.dry_run, user_id=args.user_id, batch_size=args.batch_size)
    elapsed = (datetime.now() - started).total_seconds()
    logger.info("Migration finished in %.1f seconds", elapsed)


if __name__ == "__main__":
    main()
