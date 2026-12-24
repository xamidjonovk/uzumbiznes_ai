"""Matn va vektor orasidagi bog‘lanishni saqlaydigan NumPy indeksi."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Protocol

import numpy as np
from numpy.typing import NDArray

from ..storage import atomic_output, parse_jsonl


class TextEncoder(Protocol):
    """Indeks qurish uchun zarur bo‘lgan model interfeysi."""

    model_id: str
    dimension: int

    def encode(self, texts: Sequence[str]) -> NDArray[np.float32]:
        """Matnlar bilan bir xil tartibda birlik vektorlarni qaytaring."""
        ...


@dataclass(frozen=True)
class Corpus:
    """Bitta JSONL nusxasidagi chunklar va aynan shu nusxaning izi."""

    rows: list[dict]
    fingerprint: str

    @classmethod
    def load(cls, path: Path) -> "Corpus":
        """Matn va fayl izini bir xil baytlardan oling. Takroriy ID’larni rad eting."""
        content = path.read_bytes()
        rows = list(parse_jsonl(content.decode("utf-8").splitlines(), path))
        if not rows:
            raise ValueError("chunks.jsonl bo‘sh. Avval 37-darsdagi chunkingni bajaring.")
        ids = set()
        for row in rows:
            if any(
                not isinstance(row.get(key), str) or not row[key].strip()
                for key in ("id", "text", "source_url")
            ):
                raise ValueError("Har chunkda id, text va source_url bo‘lishi kerak.")
            if row["id"] in ids:
                raise ValueError(f"Chunk ID takrorlangan: {row['id']}")
            ids.add(row["id"])
        return cls(rows, sha256(content).hexdigest())


def build_index(
    corpus: Corpus,
    encoder: TextEncoder,
    path: Path,
    batch_size: int = 12,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[int, int]:
    """Chunklarni guruhlab hisoblang va ularning asl tartibini saqlang.

    Uzunligi o‘xshash matnlar birga ishlansa, padding kamayadi. Natijani
    asl indekslarga yozamiz, shunda vektor bilan chunk ID’si ajralmaydi.
    """
    if batch_size < 1:
        raise ValueError("Guruh hajmi kamida 1 bo‘lishi kerak.")
    rows = corpus.rows
    vectors = np.empty((len(rows), encoder.dimension), dtype=np.float32)
    order = sorted(range(len(rows)), key=lambda i: rows[i].get("tokens", 0))
    for start in range(0, len(order), batch_size):
        indices = order[start : start + batch_size]
        batch = encoder.encode([rows[i]["text"] for i in indices])
        if batch.shape != (len(indices), encoder.dimension):
            raise ValueError("Model qaytargan vektorlar shakli kutilganidan farq qiladi.")
        vectors[indices] = batch
        if progress:
            progress(start + len(indices), len(rows))

    _validate_vectors(vectors, len(rows), encoder.dimension)
    with atomic_output(path) as staged, staged.open("wb") as file:
        np.savez_compressed(
            file,
            vectors=vectors,
            ids=[row["id"] for row in rows],
            corpus_sha256=corpus.fingerprint,
            model=encoder.model_id,
        )
    return vectors.shape


def _validate_vectors(vectors: NDArray, count: int, dimension: int) -> None:
    """Cosine hisobida ishlatiladigan matritsa shakli va qator uzunligini tekshiring."""
    if vectors.shape != (count, dimension) or vectors.dtype != np.float32:
        raise ValueError("Indeks o‘lchami yoki son turi mos kelmadi. tayyorla buyrug‘ini bajaring.")
    if not np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5):
        raise ValueError("Indeksda yaroqsiz vektor bor. tayyorla buyrug‘ini bajaring.")


def load_index(path: Path, corpus: Corpus, model_id: str, dimension: int) -> NDArray[np.float32]:
    """Faqat joriy korpus, model versiyasi va o‘lchamga mos indeksni o‘qing."""
    with np.load(path, allow_pickle=False) as cache:
        if (
            cache["corpus_sha256"].item() != corpus.fingerprint
            or cache["model"].item() != model_id
            or cache["ids"].tolist() != [row["id"] for row in corpus.rows]
        ):
            raise ValueError("Korpus yoki model o‘zgargan. tayyorla buyrug‘ini qayta bajaring.")
        vectors = cache["vectors"]
    _validate_vectors(vectors, len(corpus.rows), dimension)
    return vectors
