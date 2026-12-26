"""HTTP so‘rovi savolni bir marta kodlashi va kerakli manbani qaytarishini tekshiramiz."""

import numpy as np
from fastapi.testclient import TestClient

from uzumbiznes_ai.retrieval.index import Corpus, build_index, load_index
from uzumbiznes_ai.retrieval.search import SearchEngine
from uzumbiznes_ai.storage import write_jsonl
from uzumbiznes_ai.web.app import create_app


def test_web_search_reuses_index_and_returns_full_passages(tmp_path):
    """Eng yaqin parcha faylning oxirida. Brauzer faqat yuqoridagi satrlar bilan cheklanmasin."""
    rows = [
        {"id": str(i), "text": f"Matn {i}", "source_url": f"https://example.org/#{i}"}
        for i in range(4)
    ]
    rows[-1]["text"] += " batafsil" * 100
    path = tmp_path / "chunks.jsonl"
    write_jsonl(path, rows)
    corpus = Corpus.load(path)
    calls = []

    class Encoder:
        """Har bir matnga boshqa yo‘nalish, savolga esa mos matnning yo‘nalishini beramiz."""

        model_id = "test"
        dimension = 4

        def encode(self, texts):
            calls.append(texts)
            positions = {row["text"]: i for i, row in enumerate(rows)}
            positions.update({"Qaytarish": 3, "Qadoqlash": 1})
            return np.eye(4, dtype=np.float32)[[positions[text] for text in texts]]

    encoder = Encoder()
    index = tmp_path / "index.npz"
    build_index(corpus, encoder, index)
    vectors = load_index(index, corpus, encoder.model_id, encoder.dimension)
    calls.clear()
    with TestClient(create_app(SearchEngine(encoder, corpus, vectors))) as client:
        assert client.get("/").status_code == 200
        assert client.get("/static/search.js").status_code == 200
        assert client.get("/api/index").json() == {"chunks": 4, "dimension": 4}
        for question in ("   ", "a" * 1001):
            assert client.post("/api/search", json={"question": question}).status_code == 422
        hits = client.post("/api/search", json={"question": " Qaytarish "}).json()
        assert [hit["chunk_id"] for hit in hits] == ["3", "0", "1"]
        assert hits[0]["text"] == rows[3]["text"]
        assert hits[0]["source_url"] == rows[3]["source_url"]
        assert hits[0]["score"] == 1
        assert (
            client.post("/api/search", json={"question": "Qadoqlash"}).json()[0]["chunk_id"] == "1"
        )
    assert calls == [["Qaytarish"], ["Qadoqlash"]]
