"""UTF-8 ma’lumotlarni faylga yozish va o‘qish."""

import json
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any


@contextmanager
def atomic_output(path: Path) -> Iterator[Path]:
    """Avval vaqtinchalik faylga yozing. Faqat muvaffaqiyatdan keyin aslini almashtiramiz.

    Vaqtinchalik papka maqsad bilan bitta diskda bo‘ladi. Yozish uzilsa,
    keyingi buyruq avvalgi to‘liq faylni o‘qiy oladi.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as directory:
        staged = Path(directory) / path.name
        yield staged
        staged.replace(path)


def read_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    """Har satrni bitta obyekt sifatida o‘qing. Xatoda satr raqamini ko‘rsating."""
    with path.open(encoding="utf-8") as file:
        yield from parse_jsonl(file, path)


def parse_jsonl(lines: Iterable[str], path: Path) -> Iterator[dict[str, Any]]:
    """Fayl yoki xotiradagi JSONL satrlarini bir xil qoida bilan tekshiring."""
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"{path}:{number} — JSON yozuvi buzilgan") from error
        if not isinstance(record, dict):
            raise ValueError(f"{path}:{number} — JSON obyekt kutilgan")
        yield record


def write_jsonl(path: Path, records: Iterable[dict]) -> None:
    """Har bo‘lim yoki chunkni bitta satrda, o‘zbekcha harflarni saqlab yozing."""
    with atomic_output(path) as staged, staged.open("w", encoding="utf-8", newline="\n") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")


def write_json(path: Path, data: dict) -> None:
    """Manifest va hisobotni odam o‘qiy oladigan ko‘rinishda yozing."""
    with atomic_output(path) as staged:
        staged.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
