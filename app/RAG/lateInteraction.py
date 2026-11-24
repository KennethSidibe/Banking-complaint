# Stage 3: late interaction, a simplified ColBERT. Off for the openai provider.
from __future__ import annotations

import torch
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file
from transformers import AutoModel, AutoTokenizer

from RAG.config import RAG_config
from RAG.ragTypes import Candidate, Reranker, top_k


class LateInteractionReranker(Reranker):
    """Score candidates by matching query tokens to chunk tokens (a simplified ColBERT)."""

    name = "late_interaction"

    def __init__(self, cfg: RAG_config) -> None:
        self.cfg = cfg
        self.tokenizer = AutoTokenizer.from_pretrained(cfg.late_model)
        self.model = AutoModel.from_pretrained(cfg.late_model).eval()

        # AutoModel skips the model's final layer, which shrinks 384 numbers to 96.
        weights_path = hf_hub_download(cfg.late_model, "model.safetensors")
        self.projection = load_file(weights_path)["linear.weight"]

    def _encode(self, texts: list[str], max_length: int) -> tuple[torch.Tensor, torch.Tensor]:
        """Return one normalized vector per token, and a mask marking the real tokens."""
        encoded = self.tokenizer(
            texts,
            padding=True,
            truncation=True,
            max_length=max_length,
            return_tensors="pt",
        )
        with torch.no_grad():
            hidden = self.model(**encoded).last_hidden_state

        projected = hidden @ self.projection.T
        embeddings = torch.nn.functional.normalize(projected, p=2, dim=-1)
        mask = encoded["attention_mask"].bool()
        return embeddings, mask

    def _maxsim(self, query_matrix: torch.Tensor, doc_matrix: torch.Tensor) -> float:
        """Find each query token's best match in the chunk, then add those matches up."""
        similarities = query_matrix @ doc_matrix.T
        best_matches = similarities.max(dim=1).values
        return float(best_matches.sum())

    def rerank(self, query: str, candidates: list[Candidate]) -> list[Candidate]:
        """Return the candidates with the highest MaxSim scores, best first."""
        query_embeddings, query_mask = self._encode([query], self.cfg.query_max_length)
        query_matrix = query_embeddings[0][query_mask[0]]

        reranked = []
        batch_size = self.cfg.late_batch_size
        for start in range(0, len(candidates), batch_size):
            batch = candidates[start : start + batch_size]
            texts = [candidate.chunk.text for candidate in batch]
            doc_embeddings, doc_mask = self._encode(texts, self.cfg.doc_max_length)

            for position, candidate in enumerate(batch):
                # The mask drops padding, which is only there to even out the lengths.
                doc_matrix = doc_embeddings[position][doc_mask[position]]
                score = self._maxsim(query_matrix, doc_matrix)
                reranked.append(candidate.rescored(self.name, score))

        return top_k(reranked, self.cfg.late_k)
