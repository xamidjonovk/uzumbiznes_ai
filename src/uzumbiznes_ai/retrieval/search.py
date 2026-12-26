"""Birlik vektorlarning cosine o‘xshashligi bo‘yicha aniq qidiruv."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from .index import Corpus, TextEncoder


@dataclass(frozen=True)
class Hit:
    """Qidiruv natijasi. Ball bilan birga manba matni va havolasi ham qaytadi."""

    chunk_id: str
    score: float
    heading: str
    text: str
    source_url: str


@dataclass(frozen=True)
class SearchEngine:
    """Bir marta yuklangan model, korpus va vektorlar bilan ko‘p savolga javob izlang."""

    encoder: TextEncoder
    corpus: Corpus
    vectors: NDArray[np.float32]

    def ask(self, question: str, top_k: int = 3) -> list[Hit]:
        """Faqat savolni kodlang. Har safar barcha saqlangan vektorlar bilan solishtiring."""
        vector = self.encoder.encode([question])[0]
        return search(self.corpus, self.vectors, vector, top_k)


def search(
    corpus: Corpus, vectors: NDArray[np.float32], question: NDArray[np.float32], top_k: int = 3
) -> list[Hit]:
    """Savol vektorini barcha chunk bilan solishtiring va eng yaqinlarini qaytaring.

    Vektorlar normallangan bo‘lgani uchun skalyar ko‘paytma cosine ballini beradi.
    Ball teng bo‘lsa, korpusdagi asl tartib saqlanadi.
    """
    if top_k < 1:
        raise ValueError("top_k kamida 1 bo‘lsin.")
    if vectors.ndim != 2 or vectors.shape[0] != len(corpus.rows):
        raise ValueError("Har bir chunk uchun bitta vektor kerak.")
    if question.shape != (vectors.shape[1],) or not np.isclose(np.linalg.norm(question), 1):
        raise ValueError("Savol vektori indeksga mos va birlik uzunlikda bo‘lishi kerak.")
    scores = vectors @ question
    best = np.argsort(-scores, kind="stable")[:top_k]
    results = []
    for i in best:
        row = corpus.rows[i]
        results.append(
            Hit(
                chunk_id=row["id"],
                score=float(scores[i]),
                heading=" › ".join(row.get("heading_path", [])) or row.get("source_id", row["id"]),
                text=row["text"],
                source_url=row["source_url"],
            )
        )
    return results
