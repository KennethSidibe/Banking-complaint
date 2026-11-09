# Copied from Sprint 2/RAG-Test/app_modular_rag.py on 2026-11-09.
# Every line changed for the app is tagged "# App:" (search for it to see the differences).
# Run from app/:  ../.venv/bin/python -m RAG.app_modular_rag "your question"

import csv  # App: the manifest is a csv file
import hashlib
import json
import os
import re
import sys  # Step 6
import time  # Step 6
import warnings
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from pathlib import Path  # App: paths are relative to this file, not to the folder you run from

import docx  # App: python-docx reads the .docx policies (replaces pypdf)
import ollama
from chromadb.api import ClientAPI
from docx.table import Table  # App
from dotenv import load_dotenv  # App: OPENAI_API_KEY lives in secrets/.env.dev
from openai import OpenAI  # App: OpenAI provider
from rank_bm25 import BM25Okapi
from langchain_openai import ChatOpenAI, OpenAIEmbeddings  # App: OpenAI provider

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings  # App: type shared by OpenAI and Ollama embeddings
from langchain_core.language_models import BaseChatModel  # App: type shared by ChatOpenAI and ChatOllama
from langchain_ollama import OllamaEmbeddings
from openai.types.shared import ReasoningEffort  # App

import torch
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file
from transformers import AutoModel, AutoTokenizer

from sentence_transformers import CrossEncoder  # Step 5
from langchain_core.output_parsers import StrOutputParser  # Step 6
from langchain_core.prompts import ChatPromptTemplate  # Step 6
from langchain_ollama import ChatOllama  # Step 6

from database.chromaManager import CHROMA_PATH, getChromaClient  # App: one chroma store for the whole app


# langchain-community is being sunset and has no replacement yet. Hide only that notice.
# This must stay above the langchain_community imports, which trigger the warning.
warnings.filterwarnings(
    "ignore",
    message="`langchain-community` is being sunset",
    category=DeprecationWarning,
)

from langchain_community.retrievers import BM25Retriever
from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
    SentenceTransformersTokenTextSplitter,
)

RAG_DIR = Path(__file__).parent  # App
POLICIES_DIR = RAG_DIR.parent.parent / "policies"  # App: the policies folder at the repo root

# App: the app loads this file too, this is for running the RAG on its own (python -m RAG.app_modular_rag)
load_dotenv(RAG_DIR.parent / "secrets" / ".env.dev")

# App: ===== PROVIDER SELECTOR =====
# "openai": OpenAI embeddings + gpt-6-luna, no late interaction (light on the machine, costs ~$0.0002 a question)
# "local":  Ollama nomic-embed-text + qwen3-nothink and every local stage (free, but heavy on an 8 GB Mac)
PROVIDER = "openai"


@dataclass(frozen=True)
class RAG_config():
    provider: str = "local"  # App: "local" or "openai", picked with PROVIDER above
    use_late_interaction: bool = True  # App: the ColBERT stage, off for openai
    reasoning_effort: ReasoningEffort = "none"  # App: openai only, "none" = no thinking
    policies_dir :str = str(POLICIES_DIR)  # App: replaces pdf_path
    manifest_path :str = str(POLICIES_DIR / "05_Manifests_and_Guides" / "knowledge_base_manifest.csv")  # App
    chunks_dir :str = str(RAG_DIR / "chunks")  # App: the chunk cache lives in RAG/
    chunk_size :int = 1000
    tokens_per_chunk:int = 256
    min_chunk_chars :int = 50
    # Num of results to return
    bm25_k: int = 100
    chroma_path :str = CHROMA_PATH  # App: app-wide store from database/chromaManager.py
    collection_py:str = "policies_py"  # App: new collections for the policies
    collection_lc:str = "policies_lc"  # App
    EMBED_MODEL :str = "nomic-embed-text"
    embed_batch_size: int = 32
    bi_encoder_k:int = 30

    late_model: str = "answerdotai/answerai-colbert-small-v1"
    query_max_length: int = 32
    doc_max_length: int = 260
    late_batch_size: int = 8
    late_k: int = 12

    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"  # Step 5
    cross_encoder_k: int = 8  # Step 5
    context_k: int = 5  # Step 6
    llm_model: str = "qwen3-nothink:latest"  # Step 6


# App: one config per provider. Each has its own Chroma collections, because OpenAI vectors
# have 1536 numbers and nomic-embed-text ones 768, they can't share a collection
LOCAL_CONFIG = RAG_config()
OPENAI_CONFIG = RAG_config(
    provider="openai",
    EMBED_MODEL="text-embedding-3-small",
    llm_model="gpt-6-luna",
    collection_py="policies_py_openai",
    collection_lc="policies_lc_openai",
    use_late_interaction=False,
)
CONFIG = OPENAI_CONFIG if PROVIDER == "openai" else LOCAL_CONFIG

# App: questions about the bank policies, the last one is not in them on purpose
TEST_QUERIES = [
    "Who must approve a compensation payment of CAD 1,000.01?",
    "What must be recorded when a complaint is received?",
    "How should a complaint involving suspected fraud be handled?",
    "What evidence is expected during a complaint investigation?",
    "What is the capital of France?",
]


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


def make_chunk_id(text:str) -> str:
    encoded_text = text.encode()
    full_hash = hashlib.sha1(encoded_text).hexdigest()
    return full_hash[:12]

def to_chunks(texts: list[str], min_chars:int, source_id:str = "", title:str = "") -> list[Chunk]:  # App: source_id, title

    chunks = []
    seen_ids = set()
    too_short = []
    duplicate_count = 0

    for text in texts:
        if len(text) < min_chars:
            too_short.append(text)
            continue

        # App: the source id is part of the hash, so the same text in two policies gets two ids
        chunk_id = make_chunk_id(source_id + text)
        if chunk_id in seen_ids:
            duplicate_count += 1
            continue

        seen_ids.add(chunk_id)
        chunks.append(Chunk(id=chunk_id, text=text, source_id=source_id, title=title))  # App

    return chunks

def tokenize(text:str) -> list[str]:
    lowered_text = text.lower()
    return re.findall(r"[a-z0-9]+", lowered_text)

def top_k(candidates:list[Candidate], k:int) -> list[Candidate]:
    ranked = sorted(candidates,
                    key=lambda candidate: candidate.score, reverse=True)
    return ranked[:k]

def print_candidates(candidates: list[Candidate], n:int = 5, title:str = "") -> None:
    print(f"\n ---- {title} ----")
    for candidate in candidates[:n]:
        print(f"{candidate.score:.2f}  {candidate.chunk.text[:70]}")

def chunk_to_document(chunk: Chunk) -> Document:
    """Convert a Chunk to a LangChain Document, keeping its id."""
    return Document(id=chunk.id, page_content=chunk.text)


def build_splitters(cfg:RAG_config) -> tuple [RecursiveCharacterTextSplitter,
            SentenceTransformersTokenTextSplitter]:

    character_splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", ". ", " ", ""],
        chunk_size=cfg.chunk_size,
        chunk_overlap=0
    )
    token_splitter = SentenceTransformersTokenTextSplitter(
        chunk_overlap=0,
        tokens_per_chunk=cfg.tokens_per_chunk
    )
    return character_splitter, token_splitter


# App: replaces PyPdfChunker and LCPdfChunker
class PyDocxChunker:
    """Python version: read each approved policy with python-docx, then split it on its own."""

    name = "docx"

    def __init__(self, cfg: RAG_config) -> None:
        self.cfg = cfg

    def load(self) -> list[Chunk]:
        """Split every approved policy, so each chunk comes from exactly one policy."""
        # built once here: the token splitter loads a model, so building it per policy loaded it 12 times
        splitters = build_splitters(self.cfg)
        chunks = []
        for row in self.read_manifest():
            path = os.path.join(self.cfg.policies_dir, row["relative_path"])
            text = self.read_document(path)
            token_texts = self._split(text, splitters)
            chunks += to_chunks(token_texts, self.cfg.min_chunk_chars, row["source_id"], row["title"])
        return chunks

    def read_manifest(self) -> list[dict[str, str]]:
        """Return the manifest rows with status Approved, so superseded policies are never loaded."""
        # utf-8-sig drops the invisible BOM that Excel puts at the start of a csv
        with open(self.cfg.manifest_path, newline="", encoding="utf-8-sig") as manifest_file:
            rows = list(csv.DictReader(manifest_file))
        return [row for row in rows if row["status"] == "Approved"]

    def read_document(self, path: str) -> str:
        """Return the paragraphs and tables of one .docx, in the order they appear."""
        document = docx.Document(path)
        blocks = []
        # iter_inner_content gives paragraphs and tables in document order
        for block in document.iter_inner_content():
            if isinstance(block, Table):
                text = self._table_to_text(block)
            else:
                text = block.text.strip()
            if text:
                blocks.append(text)
        return "\n\n".join(blocks)

    def _table_to_text(self, table: Table) -> str:
        """One line per row, cells joined with ' | '."""
        lines = []
        for row in table.rows:
            cells = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                # a merged cell comes back once for every column it covers, keep it once
                if cell_text and cell_text not in cells:
                    cells.append(cell_text)
            if cells:
                lines.append(" | ".join(cells))
        return "\n".join(lines)

    def _split(self, text: str, splitters: tuple[RecursiveCharacterTextSplitter,
                                                  SentenceTransformersTokenTextSplitter]) -> list[str]:
        character_splitter, token_splitter = splitters
        character_texts = character_splitter.split_text(text)
        token_texts = []
        for character_text in character_texts:
            token_texts += token_splitter.split_text(character_text)
        # App: removed "sample = character_texts[10]", it crashed on policies with fewer than 11 pieces
        return token_texts


def load_or_build_chunks(chunker:PyDocxChunker) -> list[Chunk]:  # App: PyDocxChunker
    """Read chunks from the JSON cache,
    or build them and write the cache."""

    os.makedirs(chunker.cfg.chunks_dir, exist_ok=True)  # App
    cache_path = os.path.join(chunker.cfg.chunks_dir, f"chunks_{chunker.name}.json")  # App
    if os.path.exists(cache_path):
        with open(cache_path) as cache_file:
            items = json.load(cache_file)
        chunks = [Chunk(**item) for item in items]
        print(f"loaded {len(chunks)} from cache")
        return chunks

    chunks = chunker.load()
    items = [asdict(chunk) for chunk in chunks]
    with open(cache_path, "w") as cache_file:
        json.dump(items, cache_file)

    return chunks

class PyBM25Retriever(Retriever):

    # Python BM25 retriever flow
    # load page
    # split text
        # recursive sentence
        # tokenize with sentence transformer
    # chunk tokens

    # INIT
        # tokenize each chunk's text (whole chunk) into unique words
        # retriever count words, chars and IDF based on all chunks' token


    # tokenize query
    # rank chunks with query


    name = "bm25"

    def __init__(self, chunks: list[Chunk], cfg:RAG_config) -> None:
        self.chunks = chunks
        self.cfg = cfg
        tokenized_corpus = [tokenize(chunk.text) for chunk in chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def retrieve(self, query:str) -> list[Candidate]:
        query_tokens = tokenize(query)
        scores = self.bm25.get_scores(query_tokens)

        candidates = []
        for chunk, score in zip(self.chunks, scores):
            bm25_score = float(score)
            candidates.append(Candidate(chunk=chunk,
                                        score = bm25_score,
                                        trail={self.name:bm25_score}))

        return top_k(candidates, self.cfg.bm25_k)

class LCBM25Retriever(Retriever):
    """LangChain version: BM25Retriever does the scoring but hides the scores."""

    name = "bm25_lc"

    def __init__(self, chunks: list[Chunk], cfg: RAG_config) -> None:
        self.chunks_by_id = {chunk.id: chunk for chunk in chunks}
        documents = [chunk_to_document(chunk) for chunk in chunks]
        self.retriever = BM25Retriever.from_documents(
            documents,
            k=cfg.bm25_k,
            preprocess_func=tokenize,
        )

    def retrieve(self, query: str) -> list[Candidate]:
        documents = self.retriever.invoke(query)

        candidates = []
        for rank, document in enumerate(documents):
            assert document.id is not None
            chunk = self.chunks_by_id[document.id]
            # BM25Retriever returns no scores, so this is based on rank only.
            rank_score = 1 / (rank + 1)
            candidates.append(Candidate(chunk=chunk,
                                        score=rank_score,
                                        trail={self.name:rank_score}))

        return candidates

def get_chroma_client(cfg: RAG_config) -> ClientAPI:
    """Open the Chroma database stored on disk."""
    return getChromaClient(cfg.chroma_path)  # App: the app-wide client


def chunk_metadata(chunk: Chunk) -> dict[str, str]:  # App
    """The labels stored next to each embedding in Chroma."""
    return {"source_id": chunk.source_id, "title": chunk.title}


# App: ===== OPENAI CLIENT AND EMBEDDINGS FOR BOTH PROVIDERS =====
openai_client: OpenAI | None = None

def get_openai_client() -> OpenAI:
    """Create the OpenAI client once. It reads OPENAI_API_KEY from the environment."""
    global openai_client
    if openai_client is None:
        openai_client = OpenAI()
    return openai_client

# nomic-embed-text was trained with these prefixes, OpenAI's models don't use them
def document_prefix(cfg: RAG_config) -> str:
    return "" if cfg.provider == "openai" else "search_document: "

def query_prefix(cfg: RAG_config) -> str:
    return "" if cfg.provider == "openai" else "search_query: "

def embed_documents(cfg: RAG_config, texts: list[str]) -> list[list[float]]:
    """Return one vector per text, from OpenAI or Ollama depending on the provider."""
    texts = [document_prefix(cfg) + text for text in texts]
    if cfg.provider == "openai":
        response = get_openai_client().embeddings.create(model=cfg.EMBED_MODEL, input=texts)
        return [item.embedding for item in response.data]
    response = ollama.embed(model=cfg.EMBED_MODEL, input=texts)
    return [list(vector) for vector in response.embeddings]

def embed_query(cfg: RAG_config, query: str) -> list[float]:
    """Return the question's vector, from OpenAI or Ollama depending on the provider."""
    text = query_prefix(cfg) + query
    if cfg.provider == "openai":
        response = get_openai_client().embeddings.create(model=cfg.EMBED_MODEL, input=[text])
        return response.data[0].embedding
    response = ollama.embed(model=cfg.EMBED_MODEL, input=text)
    return list(response.embeddings[0])


class PyBiEncoderReranker(Reranker):
    """Python version: embed with Ollama and search with Chroma directly."""

    # BiEncoder Workflow

    # get chunk from BM25 retriever
    # embed chunks using embed model, only un-embedded chunks
    # store newly embedded chunks in chroma db
    # embed query
    # query chroma db most relevant score based on embedded query
    # output k relevant embeddings
    # retrieve relevant scores based on embeddings ids

    name = "bi_encoder"

    def __init__(self, cfg: RAG_config) -> None:
        self.cfg = cfg
        client = get_chroma_client(cfg)
        self.collection = client.get_or_create_collection(
            name=cfg.collection_py,
            configuration={"hnsw": {"space": "cosine"}},
            embedding_function=None,
        )

    def index(self, chunks: list[Chunk]) -> None:
        """Embed and store only the chunks Chroma doesn't have yet."""
        all_ids = [chunk.id for chunk in chunks]
        found = self.collection.get(ids=all_ids, include=[])
        existing_ids = set(found["ids"])
        missing = [chunk for chunk in chunks if chunk.id not in existing_ids]

        print(f"{self.name}: {len(existing_ids)} already stored, embedding {len(missing)}")
        batch_size = self.cfg.embed_batch_size

        for start in range(0, len(missing), batch_size):
            batch = missing[start:start+batch_size]
            vectors = embed_documents(self.cfg, [chunk.text for chunk in batch])  # App: OpenAI or Ollama
            self.collection.upsert(
                ids= [chunk.id for chunk in batch],
                embeddings=[list(vector) for vector in vectors],  # App
                documents = [chunk.text for chunk in batch],
                metadatas=[chunk_metadata(chunk) for chunk in batch],  # App
            )

    def rerank(self, query: str, candidates: list[Candidate]) -> list[Candidate]:
        candidates_by_id = {
            candidate.chunk.id:candidate for candidate in candidates
        }
        query_embedding = embed_query(self.cfg, query)  # App: OpenAI or Ollama

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=self.cfg.bi_encoder_k,
            ids=list(candidates_by_id),
            include=["distances"])
        distances = results["distances"]
        assert distances is not None

        reranked = []
        for chunk_id, distance in zip(results["ids"][0], distances[0]):
            similarity = 1 - distance
            candidate = candidates_by_id[chunk_id]
            reranked.append(candidate.rescored(self.name, similarity))


        return reranked

class LCBiEncoderReranker(Reranker):
    """LangChain version: the store embeds and searches for you."""

    name = "bi_encoder_lc"

    def __init__(self, cfg: RAG_config) -> None:
        self.cfg = cfg
        # App: OpenAI or Ollama, both are LangChain Embeddings so Chroma takes either
        embeddings: Embeddings
        if cfg.provider == "openai":
            embeddings = OpenAIEmbeddings(model=cfg.EMBED_MODEL)
        else:
            embeddings = OllamaEmbeddings(model=cfg.EMBED_MODEL)
        self.store = Chroma(
            client=get_chroma_client(cfg),
            collection_name=cfg.collection_lc,
            embedding_function=embeddings,
            collection_configuration={"hnsw": {"space": "cosine"}},
        )

    def index(self, chunks: list[Chunk]) -> None:
        """Embed and store only the chunks Chroma doesn't have yet."""
        all_ids = [chunk.id for chunk in chunks]
        found = self.store.get(ids=all_ids, include=[])
        existing_ids = set(found["ids"])
        missing = [chunk for chunk in chunks if chunk.id not in existing_ids]
        print(f"{self.name}: {len(existing_ids)} already stored, embedding {len(missing)}")

        batch_size = self.cfg.embed_batch_size
        for start in range(0, len(missing), batch_size):
            batch = missing[start : start + batch_size]
            texts = [document_prefix(self.cfg) + chunk.text for chunk in batch]  # App: prefix only for nomic
            self.store.add_texts(
                texts,
                metadatas=[chunk_metadata(chunk) for chunk in batch],  # App
                ids=[chunk.id for chunk in batch],
            )

    def rerank(self, query: str, candidates: list[Candidate]) -> list[Candidate]:
        candidates_by_id = {candidate.chunk.id: candidate for candidate in candidates}

        results = self.store.similarity_search_with_score(
            query_prefix(self.cfg) + query,  # App: prefix only for nomic
            k=self.cfg.bi_encoder_k,
            ids=list(candidates_by_id),
        )

        reranked = []
        for document, distance in results:
            assert document.id is not None  # we set every id in index
            similarity = 1 - distance
            candidate = candidates_by_id[document.id]
            reranked.append(candidate.rescored(self.name, similarity))
        return reranked

# ===== LATE INTERACTION =====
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


# ===== STEP 5: CROSS-ENCODER =====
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


# ===== STEP 6: CONTEXT AND GENERATION =====
# App: the assistant answers from the bank policies, not the annual report
SYSTEM_PROMPT = (
    "You are a complaint policy assistant for bank complaint analysts. "
    "Answer only from the numbered context. Cite sources like [1]. "
    "If the context does not contain the answer, say you cannot find it in the policies."
)
USER_PROMPT = "Context:\n{context}\n\nQuestion: {question}"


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


class PyGenerator(Generator):
    """Python version: send the prompt to Ollama directly."""

    name = "ollama"

    def __init__(self, cfg: RAG_config) -> None:
        self.cfg = cfg

    def generate(self, query: str, context: str) -> str:
        """Ask the LLM to answer from the context only."""
        user_message = USER_PROMPT.format(context=context, question=query)
        # App: OpenAI. No temperature: reasoning models such as gpt-6-luna may refuse it
        if self.cfg.provider == "openai":
            openai_response = get_openai_client().chat.completions.create(
                model=self.cfg.llm_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                reasoning_effort=self.cfg.reasoning_effort,
            )
            return openai_response.choices[0].message.content or ""

        response = ollama.chat(
            model=self.cfg.llm_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            options={"temperature": 0},
        )
        return response.message.content or ""


class LCGenerator(Generator):
    """LangChain version: a prompt, a model and a parser joined into one chain."""

    name = "lcel"

    def __init__(self, cfg: RAG_config) -> None:
        prompt = ChatPromptTemplate.from_messages(
            [("system", SYSTEM_PROMPT), ("human", USER_PROMPT)]
        )
        # App: OpenAI or Ollama, the rest of the chain doesn't change
        model: BaseChatModel
        if cfg.provider == "openai":
            model = ChatOpenAI(model=cfg.llm_model, reasoning_effort=cfg.reasoning_effort)
        else:
            model = ChatOllama(model=cfg.llm_model, temperature=0)
        self.chain = prompt | model | StrOutputParser()

    def generate(self, query: str, context: str) -> str:
        """Fill in the prompt, call the model and return its text, in one call."""
        return self.chain.invoke({"context": context, "question": query})


# ===== STEP 6: RUN THE WHOLE PIPELINE =====
def build_funnel(cfg: RAG_config) -> tuple[Retriever, list[Reranker]]:
    """Load the chunks and set up every ranking stage, from BM25 to the cross-encoder."""
    chunks = load_or_build_chunks(PyDocxChunker(cfg))  # App
    retriever = PyBM25Retriever(chunks, cfg)
    bi_encoder = PyBiEncoderReranker(cfg)
    bi_encoder.index(chunks)

    rerankers: list[Reranker] = [bi_encoder]
    # App: off for openai, it is the heaviest local stage and barely changed the results in RAG-Test
    if cfg.use_late_interaction:
        rerankers.append(LateInteractionReranker(cfg))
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


# ===== MAIN =====
if __name__ == "__main__":
    # Step 6: `python -m RAG.app_modular_rag "your question"` (from app/) answers it.  # App: -m, so "database" can be imported
    # With no question, it runs the Step 6 check. To run another check, replace check_generate().
    question = " ".join(sys.argv[1:])
    if question:
        ask([question])
    else:
        check_generate()
