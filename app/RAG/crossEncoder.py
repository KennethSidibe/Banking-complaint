# ===== STEP 5: CROSS-ENCODER =====
# Stage 4: read the question and each chunk together and keep the most relevant.
from __future__ import annotations

from sentence_transformers import CrossEncoder  # Step 5

from RAG.config import RAG_config
from RAG.ragTypes import Candidate, Reranker, top_k


class PyCrossEncoderReranker(Reranker):
    """Score each question and chunk pair by reading them together."""

    name = "cross_encoder"

    def __init__(self, cfg: RAG_config) -> None:
        self.cfg = cfg
        self.model = CrossEncoder(cfg.cross_encoder_model)

    def rerank(self, query: str, candidates: list[Candidate]) -> list[Candidate]:
        """Return the candidates the model rates most relevant, best first."""
        pairs = [(query, candidate.chunk.text) for candidate in candidates]
        scores = self.model.predict(pairs)

        reranked = []
        for candidate, score in zip(candidates, scores):
            reranked.append(candidate.rescored(self.name, float(score)))
        return top_k(reranked, self.cfg.cross_encoder_k)
