"""Bo‘limlardan manbali chunklar va sifat hisobotini yaratish."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

from tokenizers import Tokenizer

from ..paths import CORPUS, WORK_DIR
from ..storage import read_jsonl, write_json, write_jsonl
from .demo import show_demo
from .split import section_chunks
from .tokenizer import load_tokenizer


def build_chunks(sections: list[dict], tokenizer: Tokenizer, budget: int) -> list[dict]:
    """Bo‘lim raqamlari orqali chunk ID’larini deterministik tartibda yarating."""
    chunks = [
        chunk
        for number, section in enumerate(sections, 1)
        for chunk in section_chunks(section, number, tokenizer, budget)
    ]
    if not chunks:
        raise ValueError("Bo‘limlar faylida qidiriladigan matn topilmadi.")
    if len({chunk["id"] for chunk in chunks}) != len(chunks):
        raise ValueError("Chunk ID’lari takrorlangan.")
    return chunks


def main() -> None:
    """Darsdagi tajribani ko‘rsating yoki to‘liq chunk faylini tayyorlang."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=CORPUS / "sections.jsonl")
    parser.add_argument("--output", type=Path, default=CORPUS / "chunks.jsonl")
    parser.add_argument("--tokenizer", type=Path, default=WORK_DIR / "uzum-tokenizer.json")
    parser.add_argument(
        "--budget", type=int, default=384, choices=range(160, 481), metavar="160–480"
    )
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    try:
        sections = list(read_jsonl(args.input))
        tokenizer = load_tokenizer(args.tokenizer)
        if args.demo:
            show_demo(sections, tokenizer, args.budget)
            return
        chunks = build_chunks(sections, tokenizer, args.budget)
        report = {
            "input_sha256": sha256(args.input.read_bytes()).hexdigest(),
            "sections": len(sections),
            "chunks": len(chunks),
            "max_tokens": max(c["tokens"] for c in chunks),
            "budget": args.budget,
            "with_table_row": sum("row" in c["unit_kinds"] for c in chunks),
            "by_source_kind": dict(Counter(item["source_kind"] for item in chunks)),
        }
        write_jsonl(args.output, chunks)
        write_json(args.output.with_name("chunks-report.json"), report)
        print(f"{len(chunks)} ta chunk saqlandi: {args.output}")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Chunking xatosi: {error}\n")
