# The RAG was copied from Sprint 2/RAG-Test/app_modular_rag.py on 2026-11-09, then split into modules.
# Every line changed for the app is tagged "# App:" (search for it to see the differences).
# Run from app/:  ../.venv/bin/python -m RAG.pipeline "your question"

# App: Python 3.13 (used by GitHub Actions) reads type hints straight away, so a class naming itself
# crashed with NameError. This makes 3.13 wait like 3.14 does. Must stay the first import
from __future__ import annotations

import os  # App: reads USE_LOCAL_MODELS
from dataclasses import dataclass
from pathlib import Path  # App: paths are relative to this file, not to the folder you run from

from dotenv import load_dotenv  # App: OPENAI_API_KEY lives in secrets/.env.dev
from openai.types.shared import ReasoningEffort  # App

from database.chromaManager import CHROMA_PATH  # App: one chroma store for the whole app

RAG_DIR = Path(__file__).parent  # App
POLICIES_DIR = RAG_DIR.parent.parent / "policies"  # App: the policies folder at the repo root

# App: the app loads this file too, this is for running the RAG on its own (python -m RAG.pipeline)
load_dotenv(RAG_DIR.parent / "secrets" / ".env.dev")

# App: ===== LOCAL MODELS SWITCH =====
# USE_LOCAL_MODELS=false in secrets/.env.dev = API only, for a small server (the t3.micro on EC2, 1 GB of RAM):
#   - no torch: no cross-encoder and no late interaction, the bi-encoder's order is the final order
#   - the policies are split with tiktoken (OpenAI's tokenizer) instead of a local model
#   - always the openai config, and the agent refuses provider "local" (no Ollama there)
# Install app/requirementsAws.txt there instead of requirements.txt.
# Not set, or anything other than false: everything as before.
USE_LOCAL_MODELS = os.getenv("USE_LOCAL_MODELS", "true").strip().lower() != "false"

# App: ===== PROVIDER SELECTOR =====
# "openai": OpenAI embeddings + gpt-6-luna, no late interaction (light on the machine, costs ~$0.0002 a question)
# "local":  Ollama nomic-embed-text + qwen3-nothink and every local stage (free, but heavy on an 8 GB Mac)
PROVIDER = "openai"


@dataclass(frozen=True)
class RAG_config():
    provider: str = "local"  # App: "local" or "openai", picked with PROVIDER above
    use_late_interaction: bool = True  # App: the ColBERT stage, off for openai
    use_local_models: bool = True  # App: False = API only, see USE_LOCAL_MODELS above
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
    use_local_models=USE_LOCAL_MODELS,  # App
)
# App: API only always takes the openai config, whatever PROVIDER says
CONFIG = OPENAI_CONFIG if PROVIDER == "openai" or not USE_LOCAL_MODELS else LOCAL_CONFIG

# App: questions about the bank policies, the last one is not in them on purpose
TEST_QUERIES = [
    "Who must approve a compensation payment of CAD 1,000.01?",
    "What must be recorded when a complaint is received?",
    "How should a complaint involving suspected fraud be handled?",
    "What evidence is expected during a complaint investigation?",
    "What is the capital of France?",
]
