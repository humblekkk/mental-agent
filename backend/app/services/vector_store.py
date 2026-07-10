"""Qdrant vector store for semantic memory retrieval.

Provides a lightweight wrapper around Qdrant with graceful degradation:
when Qdrant is unavailable, memory_service falls back to local cosine
similarity computation.
"""

import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# ── Qdrant client singleton ──────────────────────────────────────


class VectorStore:
    """Lazy-loading Qdrant client with auto-created collection."""

    def __init__(
        self,
        url: str = settings.qdrant_url,
        api_key: str | None = None,
        collection_name: str = settings.qdrant_collection,
        vector_size: int = 384,
    ) -> None:
        self._url = url
        self._api_key = api_key or settings.qdrant_api_key or None
        self._collection_name = collection_name
        self._vector_size = vector_size
        self._client = None
        self._init_attempted = False

    # ── Public API ─────────────────────────────────────────────

    @property
    def available(self) -> bool:
        """Check whether Qdrant is connected and the collection is ready."""
        if not self._init_attempted:
            self._try_init()
        return self._client is not None

    def upsert(
        self, point_id: int, vector: list[float], payload: dict | None = None
    ) -> None:
        """Insert or update a single point in the collection.

        Args:
            point_id: Typically the memory's database ID.
            vector: 384-dim embedding vector.
            payload: Optional metadata dict (e.g. user_id, type).
        """
        if not self.available:
            return
        try:
            from qdrant_client.models import PointStruct

            self._client.upsert(
                collection_name=self._collection_name,
                points=[
                    PointStruct(
                        id=point_id,
                        vector=vector,
                        payload=payload or {},
                    )
                ],
            )
        except Exception as exc:
            logger.error("Qdrant upsert failed for point %d: %s", point_id, exc)

    def search(
        self,
        vector: list[float],
        user_id: int,
        limit: int = 10,
        score_threshold: float = 0.0,
    ) -> list[dict]:
        """Search for similar vectors filtered by user_id.

        Args:
            vector: Query embedding (384-dim).
            user_id: Restrict search to this user's memories only.
            limit: Maximum number of results.
            score_threshold: Minimum similarity score (0-1). Qdrant uses
                             cosine *distance* internally; this is converted.

        Returns:
            List of dicts: {id, score, payload}.  Score is cosine similarity (0-1).
        """
        if not self.available or not vector:
            return []
        try:
            from qdrant_client.models import FieldCondition, Filter, MatchValue

            results = self._client.search(
                collection_name=self._collection_name,
                query_vector=vector,
                query_filter=Filter(
                    must=[
                        FieldCondition(
                            key="user_id",
                            match=MatchValue(value=user_id),
                        )
                    ]
                ),
                limit=limit,
                score_threshold=score_threshold,
            )
            # Qdrant cosine distance → similarity (1 - distance)
            return [
                {
                    "id": r.id,
                    "score": _distance_to_similarity(r.score),
                    "payload": r.payload or {},
                }
                for r in results
            ]
        except Exception as exc:
            logger.error("Qdrant search failed: %s", exc)
            return []

    def delete(self, point_id: int) -> None:
        """Delete a single point from the collection."""
        if not self.available:
            return
        try:
            self._client.delete(
                collection_name=self._collection_name,
                points_selector=[point_id],
            )
        except Exception as exc:
            logger.error("Qdrant delete failed for point %d: %s", point_id, exc)

    def count(self) -> int | None:
        """Return the total number of points in the collection (for health checks)."""
        if not self.available:
            return None
        try:
            info = self._client.get_collection(self._collection_name)
            return info.points_count if info else None
        except Exception:
            return None

    # ── Internal ───────────────────────────────────────────────

    def _try_init(self) -> None:
        """Attempt to connect to Qdrant and ensure the collection exists."""
        self._init_attempted = True
        try:
            from qdrant_client import QdrantClient
            from qdrant_client.models import Distance, VectorParams

            client_kwargs = {"url": self._url}
            if self._api_key:
                client_kwargs["api_key"] = self._api_key

            self._client = QdrantClient(**client_kwargs)

            # Ensure collection exists
            collections = [
                c.name for c in self._client.get_collections().collections
            ]
            if self._collection_name not in collections:
                self._client.create_collection(
                    collection_name=self._collection_name,
                    vectors_config=VectorParams(
                        size=self._vector_size,
                        distance=Distance.COSINE,
                    ),
                )
                logger.info(
                    "Qdrant collection created: %s (dim=%d)",
                    self._collection_name,
                    self._vector_size,
                )

            logger.info(
                "Qdrant connected: %s (collection: %s)",
                self._url,
                self._collection_name,
            )
        except ImportError:
            logger.warning(
                "qdrant-client not installed — "
                "falling back to local cosine similarity retrieval"
            )
            self._client = None
        except Exception as exc:
            logger.warning(
                "Qdrant unavailable (%s) — falling back to local retrieval", exc
            )
            self._client = None


# ── Helpers ──────────────────────────────────────────────────────


def _distance_to_similarity(distance: float) -> float:
    """Convert Qdrant cosine distance to similarity score.

    With normalized vectors:
      cosine_distance = 1 - cosine_similarity
    Therefore:
      cosine_similarity = 1 - cosine_distance
    """
    return max(0.0, min(1.0, 1.0 - distance))


# ── Module-level singleton ───────────────────────────────────────

vector_store = VectorStore()
