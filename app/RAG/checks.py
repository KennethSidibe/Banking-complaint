# Manual checks for each step, run by hand from app/:  ../.venv/bin/python -m RAG.checks
# It runs check_generate(). To run another check, replace check_generate() at the bottom.
from __future__ import annotations

from RAG.biEncoder import LCBiEncoderReranker, PyBiEncoderReranker
from RAG.bm25 import LCBM25Retriever, PyBM25Retriever
from RAG.config import CONFIG, TEST_QUERIES
from RAG.contextBuilder import ContextBuilder
from RAG.generators import LCGenerator, PyGenerator
from RAG.lateInteraction import LateInteractionReranker
from RAG.pipeline import answer_question, build_funnel, print_answer, run_funnel
from RAG.policyChunker import PyDocxChunker, load_or_build_chunks
from RAG.ragTypes import Candidate


def print_candidates(candidates: list[Candidate], n:int = 5, title:str = "") -> None:
    print(f"\n ---- {title} ----")
    for candidate in candidates[:n]:
        print(f"{candidate.score:.2f}  {candidate.chunk.text[:70]}")


def check_bm25() -> None:
    """Run both BM25 versions on one query and compare what they return."""
    chunks = load_or_build_chunks(PyDocxChunker(CONFIG))  # App
    query = TEST_QUERIES[0]
    print(f"\nQuery: {query}")

    py_results = PyBM25Retriever(chunks, CONFIG).retrieve(query)
    lc_results = LCBM25Retriever(chunks, CONFIG).retrieve(query)

    print_candidates(py_results, title="Python version (BM25 scores)")
    print_candidates(lc_results, title="LangChain version (rank-based scores)")

    py_ids = {candidate.chunk.id for candidate in py_results}
    lc_ids = {candidate.chunk.id for candidate in lc_results}
    print(f"\nCandidates returned: {len(py_results)} and {len(lc_results)}")
    print(f"Same ids in both: {py_ids == lc_ids}")
    print(f"Lowest Python score kept: {py_results[-1].score:.2f}")

def check_bi_encoder() -> None:
    """Index the chunks, then narrow BM25's 100 candidates to 30 with both versions."""
    chunks = load_or_build_chunks(PyDocxChunker(CONFIG))  # App
    bm25 = PyBM25Retriever(chunks, CONFIG)

    py_reranker = PyBiEncoderReranker(CONFIG)
    lc_reranker = LCBiEncoderReranker(CONFIG)
    py_reranker.index(chunks)
    lc_reranker.index(chunks)
    print(f"Stored in Chroma: {py_reranker.collection.count()}")

    for query in TEST_QUERIES[:2]:
        print(f"\nQuery: {query}")
        bm25_results = bm25.retrieve(query)
        py_results = py_reranker.rerank(query, bm25_results)
        lc_results = lc_reranker.rerank(query, bm25_results)

        print_candidates(bm25_results, n=3, title="BM25")
        print_candidates(py_results, n=3, title="Bi-encoder, Python version")
        print_candidates(lc_results, n=3, title="Bi-encoder, LangChain version")

        bm25_ids = {candidate.chunk.id for candidate in bm25_results}
        py_ids = {candidate.chunk.id for candidate in py_results}
        lc_ids = {candidate.chunk.id for candidate in lc_results}
        print(f"\nReturned: {len(py_results)} and {len(lc_results)}")
        print(f"All from BM25's candidates: {py_ids <= bm25_ids}")
        print(f"Same ids in both versions: {py_ids == lc_ids}")
        print(f"Top candidate's trail: {py_results[0].trail}")
        print(f"Top candidate Score: {lc_results[0]}\n")

        print(f"Top candidate BM25 {bm25_results[0].chunk.id} full text:\n {bm25_results[0].chunk.text} \n\n")
        print(f"Top candidate Bi Encoder {lc_results[0].chunk.id} full text:\n {lc_results[0].chunk.text}")

def print_late_shapes(late: LateInteractionReranker, query: str) -> None:
    """Print each tensor's shape as one query and two short texts pass through."""
    texts = ["supervisor approval", "compensation above the threshold requires supervisor approval"]  # App

    query_embeddings, query_mask = late._encode([query], CONFIG.query_max_length)
    doc_embeddings, doc_mask = late._encode(texts, CONFIG.doc_max_length)
    query_matrix = query_embeddings[0][query_mask[0]]
    doc_matrix = doc_embeddings[0][doc_mask[0]]
    similarities = query_matrix @ doc_matrix.T
    best_matches = similarities.max(dim=1).values

    print(f"projection:       {late.projection.shape}")
    print(f"query_embeddings: {query_embeddings.shape}")
    print(f"query_matrix:     {query_matrix.shape}")
    print(f"doc_embeddings:   {doc_embeddings.shape}")
    print(f"doc_mask[0]:      {doc_mask[0].tolist()}")
    print(f"doc_matrix:       {doc_matrix.shape}")
    print(f"similarities:     {similarities.shape}")
    print(f"best_matches:     {best_matches.shape}")
    print(f"MaxSim score:     {best_matches.sum():.2f}")


def check_late() -> None:
    """Show the tensor shapes, then narrow the bi-encoder's 30 candidates to 12."""
    chunks = load_or_build_chunks(PyDocxChunker(CONFIG))  # App
    bm25 = PyBM25Retriever(chunks, CONFIG)
    bi_encoder = PyBiEncoderReranker(CONFIG)
    bi_encoder.index(chunks)
    late = LateInteractionReranker(CONFIG)

    print_late_shapes(late, TEST_QUERIES[0])

    for query in [TEST_QUERIES[0], TEST_QUERIES[4]]:
        print(f"\nQuery: {query}")
        bm25_results = bm25.retrieve(query)
        bi_results = bi_encoder.rerank(query, bm25_results)
        late_results = late.rerank(query, bi_results)

        print_candidates(bi_results, n=3, title="Bi-encoder")
        print_candidates(late_results, n=3, title="Late interaction")

        bi_ids = {candidate.chunk.id for candidate in bi_results}
        late_ids = {candidate.chunk.id for candidate in late_results}
        print(f"\nReturned: {len(late_results)}")
        print(f"All from the bi-encoder's candidates: {late_ids <= bi_ids}")
        print(f"Score range: {late_results[-1].score:.2f} to {late_results[0].score:.2f}")
        print(f"Top candidate's trail: {late_results[0].trail}")


# ===== STEP 5: CHECK =====
def check_cross() -> None:
    """Narrow late interaction's 12 candidates to 8, and show how the order changed."""
    retriever, rerankers = build_funnel(CONFIG)
    cross_encoder = rerankers[-1]

    for query in [TEST_QUERIES[0], TEST_QUERIES[4]]:
        print(f"\nQuery: {query}")
        late_results = run_funnel(query, retriever, rerankers[:-1])
        old_ranks = {candidate.chunk.id: rank for rank, candidate in enumerate(late_results, start=1)}
        cross_results = cross_encoder.rerank(query, late_results)

        print("new  old   score  text")
        for new_rank, candidate in enumerate(cross_results, start=1):
            old_rank = old_ranks[candidate.chunk.id]
            print(f"{new_rank:>3}  {old_rank:>3}  {candidate.score:6.2f}  {candidate.chunk.text[:55]}")

        kept_ids = {candidate.chunk.id for candidate in cross_results}
        dropped = [old_ranks[candidate.chunk.id] for candidate in late_results if candidate.chunk.id not in kept_ids]
        print(f"Dropped, by old rank: {dropped}")


# ===== STEP 6: CHECK =====
def check_generate() -> None:
    """Answer every test question with the Python generator, then LangChain's on question 1."""
    retriever, rerankers = build_funnel(CONFIG)
    context_builder = ContextBuilder(CONFIG)
    py_generator = PyGenerator(CONFIG)
    lc_generator = LCGenerator(CONFIG)

    for query in TEST_QUERIES:
        answer, sources = answer_question(query, retriever, rerankers, context_builder, py_generator)
        print_answer(answer, sources)

    print("\n---- LangChain version, question 1 ----")
    lc_answer, _ = answer_question(TEST_QUERIES[0], retriever, rerankers, context_builder, lc_generator)
    print(f"\nAnswer:\n{lc_answer}")


if __name__ == "__main__":
    check_generate()
