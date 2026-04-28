from dataclasses import dataclass

import numpy as np
from sentence_transformers import SentenceTransformer

from code.registry.store import Codelist, CodelistStore

_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@dataclass
class SearchHit:
    codelist: Codelist
    score: float


class RegistrySearch:
    def __init__(self, store: CodelistStore):
        self._store = store
        self._model = SentenceTransformer(_MODEL_NAME)

    def search(self, query: str, k: int = 3) -> list[SearchHit]:
        codelists = self._store.list_all()
        if not codelists:
            return []
        corpus = [f"{c.concept_label}. {c.medical_intent}" for c in codelists]
        embs = self._model.encode(corpus + [query], normalize_embeddings=True)
        corpus_embs, query_emb = embs[:-1], embs[-1]
        scores = corpus_embs @ query_emb
        order = np.argsort(-scores)[:k]
        return [SearchHit(codelist=codelists[i], score=float(scores[i])) for i in order]
