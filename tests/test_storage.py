"""JSONL fayllari yarim yozilgan holatda qolmasligini tekshirish."""

import pytest

from uzumbiznes_ai.storage import read_jsonl, write_jsonl


def test_failed_write_keeps_previous_records(tmp_path):
    """Manba o‘qilmay qolsa, avvalgi bo‘limlar bilan ishlash mumkin."""
    path = tmp_path / "sections.jsonl"
    write_jsonl(path, [{"text": "O‘zbekcha matn"}])

    def interrupted():
        yield {"text": "Yangi matn"}
        raise OSError("Manba uzildi")

    with pytest.raises(OSError):
        write_jsonl(path, interrupted())
    assert list(read_jsonl(path)) == [{"text": "O‘zbekcha matn"}]
