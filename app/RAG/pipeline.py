# ===== STEP 6: RUN THE WHOLE PIPELINE =====
# The only file that knows the order of the stages.
# Run from app/:  ../.venv/bin/python -m RAG.pipeline "your question"
from __future__ import annotations

import sys  # Step 6
import time  # Step 6

from RAG.biEncoder import PyBiEncoderReranker
from RAG.bm25 import PyBM25Retriever
from RAG.config import CONFIG, RAG_config
from RAG.contextBuilder import ContextBuilder
from RAG.generators import PyGenerator
from RAG.policyChunker import PyDocxChunker, load_or_build_chunks
from RAG.ragTypes import Candidate, Generator, Reranker, Retriever


def build_funnel(cfg: RAG_config) -> tuple[Retriever, list[Reranker]]:
    """Load the chunks and set up every ranking stage, from BM25 to the cross-encoder."""
    chunks = load_or_build_chunks(PyDocxChunker(cfg))  # App
    retriever = PyBM25Retriever(chunks, cfg)
    bi_encoder = PyBiEncoderReranker(cfg)
    bi_encoder.index(chunks)

    rerankers: list[Reranker] = [bi_encoder]
    # App: off for openai, it is the heaviest local stage and barely changed the results in RAG-Test
    # App: both stages need torch, so they are imported only when they are used (not at all when API only)
    if cfg.use_late_interaction and cfg.use_local_models:
        from RAG.lateInteraction import LateInteractionReranker
        rerankers.append(LateInteractionReranker(cfg))
    # App: API only (USE_LOCAL_MODELS=false): no cross-encoder, the bi-encoder's order is the final order
    if cfg.use_local_models:
        from RAG.crossEncoder import PyCrossEncoderReranker
        rerankers.append(PyCrossEncoderReranker(cfg))
    return retriever, rerankers


def run_funnel(query: str, retriever: Retriever, rerankers: list[Reranker]) -> list[Candidate]:
    """Pass the question through every stage, each one narrowing the list it receives."""
    candidates = retriever.retrieve(query)
    sizes = [str(len(candidates))]
    for reranker in rerankers:
        candidates = reranker.rerank(query, candidates)
        sizes.append(str(len(candidates)))

    print(f"Funnel: {' -> '.join(sizes)}")
    return candidates


def answer_question(
    query: str,
    retriever: Retriever,
    rerankers: list[Reranker],
    context_builder: ContextBuilder,
    generator: Generator,
) -> tuple[str, list[Candidate]]:
    """Run the funnel, build the numbered context, and generate an answer from it."""
    print(f"\nQuestion: {query}")
    start = time.perf_counter()

    candidates = run_funnel(query, retriever, rerankers)
    sources = context_builder.select(candidates)
    context = context_builder.build(sources)
    answer = generator.generate(query, context)

    print(f"Context: {len(sources)} chunks | Time: {time.perf_counter() - start:.1f} s")
    return answer, sources


def print_answer(answer: str, sources: list[Candidate]) -> None:
    """Print the answer, then each numbered source with its score from every stage."""
    print(f"\nAnswer:\n{answer}")
    print("\nSources:")
    for number, candidate in enumerate(sources, start=1):
        stage_scores = []
        for stage, score in candidate.trail.items():
            stage_scores.append(f"{stage} {score:.2f}")
        print(f"[{number}] {candidate.chunk.source_id} {candidate.chunk.title}")  # App
        print(f"    {' | '.join(stage_scores)}")  # App
        print(f"    {candidate.chunk.text[:100]}")


def ask(questions: list[str]) -> None:
    """Answer each question with the full pipeline, using the Python generator."""
    retriever, rerankers = build_funnel(CONFIG)
    context_builder = ContextBuilder(CONFIG)
    generator = PyGenerator(CONFIG)

    for question in questions:
        answer, sources = answer_question(question, retriever, rerankers, context_builder, generator)
        print_answer(answer, sources)


# ===== MAIN =====
if __name__ == "__main__":
    # `python -m RAG.pipeline "your question"` (from app/) answers it.  # App: -m, so "database" can be imported
    # With no question, it runs the Step 6 check from checks.py. To run another check, use python -m RAG.checks
    question = " ".join(sys.argv[1:])
    if question:
        ask([question])
    else:
        from RAG.checks import check_generate
        check_generate()
