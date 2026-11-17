# The shapes every stage shares: a chunk, a scored candidate, and the three stage interfaces.

# App: Python 3.13 (used by GitHub Actions) reads type hints straight away, so "-> Candidate" inside
# class Candidate crashed with NameError. This makes 3.13 wait like 3.14 does. Must stay the first import
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Chunk:
    id:str
    text:str
    source_id:str = ""  # App: which policy the chunk comes from, e.g. KB-001
    title:str = ""  # App: that policy's title

@dataclass
class Candidate:
    """A chunk and its score from the latest stage."""

    chunk: Chunk
    score: float
    trail: dict[str, float]= field(default_factory=dict)
    def rescored(self, stage:str, score:float) -> Candidate:
        new_trail = {**self.trail, stage:score}
        return Candidate(chunk=self.chunk, score=score, trail=new_trail)



class Retriever(ABC):
    """First stage: searches the whole corpus."""

    name: str

    @abstractmethod
    def retrieve(self, query: str) -> list[Candidate]:
        """Return up to k candidates, best first."""

class Reranker(ABC):
    """Later stages: narrow a list of candidates."""

    name: str

    @abstractmethod
    def rerank(self, query:str, candidates:list[Candidate]) -> list[Candidate]:
        """
        return up to k of the given candidates, best first.
        """

# Step 6: the last stage writes text instead of ranking, so it gets its own interface.
class Generator(ABC):
    """Final stage: write an answer from the question and the numbered context."""

    name: str

    @abstractmethod
    def generate(self, query: str, context: str) -> str:
        """Return the answer text."""


def top_k(candidates:list[Candidate], k:int) -> list[Candidate]:
    ranked = sorted(candidates,
                    key=lambda candidate: candidate.score, reverse=True)
    return ranked[:k]
