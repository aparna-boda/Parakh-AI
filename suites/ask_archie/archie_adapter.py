"""Connects Parakh-AI to Ask-Archie.

Uses Archie's own chunking, embedding, search, reranking and prompt. Only two things differ
from the live app: it searches a frozen copy of the docs, and that copy is held in memory.
"""

import hashlib
import json
import sys
import time
from functools import partial
from pathlib import Path

import yaml

from parakh_ai.models import Case, Evidence, Response


def load_corpus(corpus: Path) -> list[dict]:
    manifest = yaml.safe_load((corpus / "manifest.yaml").read_text(encoding="utf-8"))
    return [
        {
            "tool": page["tool"],
            "category": "Parakh-AI snapshot",
            "source_url": page["url"],
            "doc_title": page["title"],
            "text": (corpus / page["file"]).read_text(encoding="utf-8"),
        }
        for page in manifest["pages"]
    ]


class ArchieAdapter:
    def __init__(
        self,
        archie_path: str,
        corpus: str,
        cache: str,
        seconds_between_questions: float = 0,
    ):
        archie = Path(archie_path).resolve()
        if not (archie / "chat" / "engine.py").exists():
            raise FileNotFoundError(f"no Ask-Archie checkout at {archie}")
        sys.path.insert(0, str(archie))

        from chat.engine import answer_question
        from chat.llm import generate
        from chat.memory import ConversationMemory
        from groq import Groq
        from retrieval.reranker import rerank
        from retrieval.searcher import load_config, search

        self.config = load_config()
        self.wait = seconds_between_questions
        self.asked = False
        self.new_memory = ConversationMemory
        self.answer_question = answer_question
        self.rerank = rerank
        self.search = partial(search, client=self._build_index(Path(corpus), Path(cache)))
        # Wait and retry when the free tier's per-minute limit is reached.
        self.generate = partial(generate, client=Groq(max_retries=6))

    def _build_index(self, corpus: Path, cache: Path):
        from ingestion.chunker import chunk_documents
        from ingestion.indexer import build_point, ensure_collections
        from qdrant_client import QdrantClient

        chunks = chunk_documents(load_corpus(corpus))
        vectors = self._embed(chunks, cache)
        client = QdrantClient(":memory:")
        collection, _ = ensure_collections(client, self.config)
        points = [build_point(v, c) for v, c in zip(vectors, chunks, strict=True)]
        client.upsert(collection_name=collection, points=points)
        print(f"Indexed {len(points)} chunks")
        return client

    def _embed(self, chunks: list[dict], cache: Path) -> list[list[float]]:
        """Embedding takes minutes on a CPU, so reuse vectors for the same text and model."""
        model = self.config["embedding"]["model_name"]
        key = json.dumps([model, [chunk["text"] for chunk in chunks]]).encode()
        file = cache / f"{hashlib.sha256(key).hexdigest()[:16]}.json"
        if file.exists():
            return json.loads(file.read_text())
        from ingestion.embedder import embed_chunks

        vectors = [vector for vector, _ in embed_chunks(chunks)]
        cache.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(vectors))
        return vectors

    def _ask(self, question: str, memory) -> tuple[str, list[dict]]:
        if self.asked:
            time.sleep(self.wait)
        self.asked = True
        used: list[dict] = []

        def rerank_and_remember(query, candidates, config):
            used[:] = self.rerank(query, candidates, config)
            return used

        result = self.answer_question(
            question,
            memory,
            self.config,
            search_fn=self.search,
            rerank_fn=rerank_and_remember,
            generate_fn=self.generate,
        )
        return result.answer, used

    def run(self, case: Case) -> Response:
        memory = self.new_memory()
        for earlier in case.history:
            self._ask(earlier, memory)  # Archie answers it, so the follow-up is realistic
        answer, used = self._ask(case.question, memory)
        return Response(
            answer=answer,
            evidence=[Evidence(source=c["source_url"], text=c["text"]) for c in used],
            metadata={"model": self.config["llm"]["model"]},
        )
