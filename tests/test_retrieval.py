"""38-dars indeksi va qidiruvini model vaznlarini yuklamasdan tekshirish."""

import numpy as np
import pytest

from uzumbiznes_ai.retrieval.index import Corpus, build_index, load_index
from uzumbiznes_ai.retrieval.search import search
from uzumbiznes_ai.storage import write_jsonl


class TwoAxisEncoder:
    """Sinovda birinchi va ikkinchi o‘qni alohida mavzularga bog‘laymiz."""

    model_id = "unit-test"
    dimension = 2

    def encode(self, texts):
        coordinates = {"Qaytarish": [1, 0], "Qadoqlash": [0, 1]}
        return np.array([coordinates[text] for text in texts], dtype=np.float32)


def test_search_preserves_id_after_batch_sorting(tmp_path):
    """Uzunlik bo‘yicha saralash natijasida manba havolalari almashib ketmasin."""
    rows = [
        {"id": "a", "text": "Qaytarish", "tokens": 12, "source_url": "https://example.org/a"},
        {"id": "b", "text": "Qadoqlash", "tokens": 2, "source_url": "https://example.org/b"},
    ]
    chunks = tmp_path / "chunks.jsonl"
    index = tmp_path / "index.npz"
    write_jsonl(chunks, rows)
    corpus = Corpus.load(chunks)
    encoder = TwoAxisEncoder()
    build_index(corpus, encoder, index, batch_size=1)
    vectors = load_index(index, corpus, encoder.model_id, 2)
    hits = search(corpus, vectors, encoder.encode(["Qaytarish"])[0], top_k=1)
    assert hits[0].chunk_id == "a"
    assert hits[0].source_url == rows[0]["source_url"]
    assert hits[0].score == 1.0

    with pytest.raises(ValueError, match="model"):
        load_index(index, corpus, "new-model", 2)
    with pytest.raises(ValueError, match="o‘lchami"):
        load_index(index, corpus, encoder.model_id, 3)
    rows[0]["text"] = "Yangi matn"
    write_jsonl(chunks, rows)
    with pytest.raises(ValueError, match="Korpus"):
        load_index(index, Corpus.load(chunks), encoder.model_id, 2)


def test_index_rejects_duplicate_ids(tmp_path):
    """Bir xil ID ikkita manbaga bog‘lanib qolsa, indeksni qurishdan oldin to‘xtaymiz."""
    path = tmp_path / "chunks.jsonl"
    row = {"id": "a", "text": "Qaytarish", "source_url": "https://example.org/a"}
    write_jsonl(path, [row, row])
    with pytest.raises(ValueError, match="takrorlangan"):
        Corpus.load(path)
