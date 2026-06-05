"""RAG over runbooks & post-mortems.

Primary backend is ChromaDB (a local vector store). Embeddings are computed
with a deterministic, offline TF-IDF vectoriser so the store needs no model
download or network access. If ChromaDB is unavailable the same TF-IDF index
is queried directly — retrieval quality is identical, only persistence differs.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ..common import console, resolve


def _chroma_available() -> bool:
    try:
        import chromadb  # noqa: F401
        return True
    except Exception:
        return False


class RunbookStore:
    def __init__(self, cfg: dict):
        rb = cfg["runbooks"]
        self.corpus_dir = resolve(rb["corpus_dir"])
        self.backend_pref = rb.get("backend", "chroma")
        self.chroma_dir = resolve(rb.get("chroma_dir", "chroma_store"))
        self.top_k = cfg["agent"].get("runbook_top_k", 3)

        self.docs: list[str] = []
        self.names: list[str] = []
        self.vectorizer: TfidfVectorizer | None = None
        self.matrix = None
        self.collection = None
        self.backend = "tfidf"

    # ── indexing ─────────────────────────────────────────────────────
    def build(self) -> "RunbookStore":
        files = sorted(Path(self.corpus_dir).glob("*.md"))
        if not files:
            raise FileNotFoundError(f"No runbooks found in {self.corpus_dir}")
        self.names = [f.stem for f in files]
        self.docs = [f.read_text(encoding="utf-8") for f in files]

        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.matrix = self.vectorizer.fit_transform(self.docs)

        if self.backend_pref == "chroma" and _chroma_available():
            self._build_chroma()
            self.backend = "chroma"
        console.print(
            f"[ok]Indexed {len(self.docs)} runbooks "
            f"(vector store backend: [metric]{self.backend}[/metric])"
        )
        return self

    def _build_chroma(self) -> None:
        import chromadb

        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(self.chroma_dir))
        try:
            client.delete_collection("runbooks")
        except Exception:
            pass
        self.collection = client.create_collection("runbooks")
        embeddings = self.matrix.toarray().astype(float).tolist()
        self.collection.add(
            ids=self.names,
            documents=self.docs,
            embeddings=embeddings,
        )

    # ── retrieval ────────────────────────────────────────────────────
    def search(self, query: str, top_k: int | None = None) -> list[dict]:
        k = top_k or self.top_k
        qv = self.vectorizer.transform([query])

        if self.backend == "chroma" and self.collection is not None:
            res = self.collection.query(
                query_embeddings=qv.toarray().astype(float).tolist(), n_results=k
            )
            out = []
            for name, doc, dist in zip(
                res["ids"][0], res["documents"][0], res["distances"][0]
            ):
                out.append(
                    {"runbook": name, "score": round(1.0 - float(dist), 4), "content": doc}
                )
            return out

        sims = cosine_similarity(qv, self.matrix)[0]
        order = np.argsort(sims)[::-1][:k]
        return [
            {"runbook": self.names[i], "score": round(float(sims[i]), 4), "content": self.docs[i]}
            for i in order
        ]
