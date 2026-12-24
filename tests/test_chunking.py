"""37-darsdagi jadval konteksti va token chegarasini tarmoqsiz tekshirish."""

from types import SimpleNamespace

from uzumbiznes_ai.chunking.build import build_chunks
from uzumbiznes_ai.corpus.html import source_sections


class WordCounter:
    """Test uchun so‘zlarni sanaymiz. Haqiqiy tajribada E5 tokenizeri ishlaydi."""

    def encode(self, text):
        return SimpleNamespace(ids=text.split())


def test_table_preserves_period_and_headers_after_split():
    """Yangi chunkda oldingi izoh ham, ikki qatorli ustun nomi ham qolishi kerak."""
    html = """
    <main><h1>Tariflar</h1><h2 id="qaytarish">Qaytarish</h2>
    <p>2026-yil aprel oyi</p>
    <table><thead>
    <tr><th rowspan="2">Toifa</th><th colspan="2">Tarif</th></tr>
    <tr><th>KGT</th><th>O‘GT</th></tr></thead>
    <tr><td>FBO</td><td>2500</td><td>5000</td></tr>
    <tr><td>FBS</td><td>1000</td><td>3000</td></tr>
    </table></main>
    """
    source = {
        "id": "demo",
        "url": "https://seller.uzum.uz/manual/uz/",
        "selector": "main",
        "kind": "qo‘llanma",
    }
    sections = source_sections(html, source)
    sections[0]["source_sha256"] = "test"
    chunks = build_chunks(sections, WordCounter(), budget=22)
    assert len(chunks) == 2
    assert all("2026-yil aprel oyi" in row["text"] for row in chunks)
    assert "Tarif / KGT = 2500" in chunks[0]["text"]
    assert "Tarif / O‘GT = 3000" in chunks[1]["text"]
    assert chunks[1]["source_url"].endswith("#qaytarish")
    assert chunks[1]["source_units"] == [3]


def test_long_row_retains_identifier_and_all_words():
    """Bitta katak chegaradan oshsa, bo‘lingan qismlar qaysi toifadan ekanini bilamiz."""
    words = [f"qism{i}" for i in range(100)]
    section = {
        "source_id": "demo",
        "title": "Tarif",
        "heading_path": ["Qadoqlash"],
        "published": "",
        "lang": "uz",
        "kind": "qo‘llanma",
        "url": "https://seller.uzum.uz/manual/uz/",
        "source_sha256": "test",
        "links": [],
        "units": [
            {
                "kind": "row",
                "context": "FBS",
                "cells": [
                    {"label": "Toifa", "value": "Kiyim"},
                    {"label": "Izoh", "value": " ".join(words)},
                ],
            }
        ],
    }
    chunks = build_chunks([section], WordCounter(), budget=24)
    assert all(row["tokens"] <= 24 for row in chunks)
    assert all("Satr: Toifa = Kiyim" in row["text"] for row in chunks)
    assert [
        word for row in chunks for word in row["text"].split() if word.startswith("qism")
    ] == words
