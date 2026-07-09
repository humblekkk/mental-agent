"""Lightweight embedding service using sentence-transformers.

Provides semantic encoding for memory retrieval with graceful degradation.
Uses the multilingual MiniLM model (~120 MB, auto-downloaded on first use).
"""

import json
import logging
import math

logger = logging.getLogger(__name__)

# ── Default model (multilingual, 384-dim, good Chinese support) ──
DEFAULT_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"


class EmbeddingService:
    """Lazy-loading embedding service with graceful degradation."""

    def __init__(self, model_name: str = DEFAULT_MODEL) -> None:
        self._model_name = model_name
        self._model = None
        self._init_attempted = False

    # ── Public API ──────────────────────────────────────────────

    @property
    def available(self) -> bool:
        """Check whether the embedding model loaded successfully."""
        if not self._init_attempted:
            self._try_load()
        return self._model is not None

    def encode(self, text: str) -> list[float] | None:
        """Encode text into a 384-dimensional embedding vector.

        Returns None if the model is unavailable or encoding fails.
        """
        if not self.available:
            return None
        if not text or not text.strip():
            return None
        try:
            # sentence-transformers encode returns numpy array
            vec = self._model.encode(text.strip(), normalize_embeddings=True)
            return vec.tolist()
        except Exception as exc:
            logger.error("Embedding encode failed: %s", exc)
            return None

    @staticmethod
    def cosine_similarity(a: list[float] | str, b: list[float] | str) -> float:
        """Cosine similarity between two vectors.

        Vectors can be lists of floats or JSON-encoded strings.
        Returns 0.0 on any parsing error.
        """
        try:
            va = _parse_vector(a)
            vb = _parse_vector(b)
            if not va or not vb or len(va) != len(vb):
                return 0.0
            dot = sum(x * y for x, y in zip(va, vb))
            norm_a = math.sqrt(sum(x * x for x in va))
            norm_b = math.sqrt(sum(x * x for x in vb))
            if norm_a == 0 or norm_b == 0:
                return 0.0
            return dot / (norm_a * norm_b)
        except Exception:
            return 0.0

    # ── Internal ────────────────────────────────────────────────

    def _try_load(self) -> None:
        """Attempt to load the sentence-transformers model once."""
        self._init_attempted = True
        try:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self._model_name)
            logger.info("Embedding model loaded: %s", self._model_name)
        except ImportError:
            logger.warning(
                "sentence-transformers not installed — "
                "falling back to keyword-based memory retrieval"
            )
        except Exception as exc:
            logger.error("Failed to load embedding model: %s", exc)


# ── Helpers ────────────────────────────────────────────────────

def _parse_vector(raw: list[float] | str) -> list[float] | None:
    """Parse a vector from a list or JSON-encoded string."""
    if isinstance(raw, list):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [float(x) for x in parsed]
        except (json.JSONDecodeError, ValueError, TypeError):
            pass
    return None


# ── Module-level singleton ─────────────────────────────────────

embedding_service = EmbeddingService()
