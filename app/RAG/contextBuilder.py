# ===== STEP 6: CONTEXT =====
# Pick the final chunks and number them, so the answer can cite [1], [2]...
from __future__ import annotations

from RAG.config import RAG_config
from RAG.ragTypes import Candidate, top_k


class ContextBuilder:
    """Pick the final chunks and format them as numbered sources for the prompt."""

    name = "context_builder"

    def __init__(self, cfg: RAG_config) -> None:
        self.cfg = cfg

    def select(self, candidates: list[Candidate]) -> list[Candidate]:
        """Keep the best context_k candidates."""
        return top_k(candidates, self.cfg.context_k)

    def build(self, selected: list[Candidate]) -> str:
        """Join the chunks into one text, numbered [1], [2] and so on, so the answer can cite them."""
        sections = []
        for number, candidate in enumerate(selected, start=1):
            chunk = candidate.chunk
            # App: the policy id and title after the number, so the model knows where each source is from
            sections.append(f"[{number}] {chunk.source_id} {chunk.title}\n{chunk.text}")
        return "\n\n".join(sections)
