# Read the approved policies and cut them into chunks, with a JSON cache so it only happens once.
from __future__ import annotations

import csv  # App: the manifest is a csv file
import hashlib
import json
import os
from dataclasses import asdict

import docx  # App: python-docx reads the .docx policies (replaces pypdf)
from docx.table import Table  # App
from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
    SentenceTransformersTokenTextSplitter,
    TextSplitter,  # App: the type of both token splitters
    TokenTextSplitter,  # App: tiktoken, used when API only
)

from RAG.config import RAG_config
from RAG.ragTypes import Chunk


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


def build_splitters(cfg:RAG_config) -> tuple [RecursiveCharacterTextSplitter, TextSplitter]:

    character_splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", ". ", " ", ""],
        chunk_size=cfg.chunk_size,
        chunk_overlap=0
    )
    if cfg.use_local_models:
        token_splitter = SentenceTransformersTokenTextSplitter(
            chunk_overlap=0,
            tokens_per_chunk=cfg.tokens_per_chunk
        )
    else:
        # App: API only: tiktoken's cl100k_base, the tokenizer of text-embedding-3-small, no local model to load
        token_splitter = TokenTextSplitter(
            encoding_name="cl100k_base",
            chunk_size=cfg.tokens_per_chunk,
            chunk_overlap=0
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

    def _split(self, text: str, splitters: tuple[RecursiveCharacterTextSplitter, TextSplitter]) -> list[str]:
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
    # App: tiktoken cuts the policies elsewhere, so API only keeps its chunks in their own cache file
    suffix = "" if chunker.cfg.use_local_models else "_tiktoken"
    cache_path = os.path.join(chunker.cfg.chunks_dir, f"chunks_{chunker.name}{suffix}.json")  # App
    if os.path.exists(cache_path):
        with open(cache_path) as cache_file:
            items = json.load(cache_file)
        chunks = [Chunk(**item) for item in items]
        print(f"loaded {len(chunks)} from cache")
        print(f"Chunk id: {chunks[0].id}")
        return chunks

    chunks = chunker.load()
    items = [asdict(chunk) for chunk in chunks]
    with open(cache_path, "w") as cache_file:
        json.dump(items, cache_file)

    return chunks
