"""Chunk chegarasini o‘lchash uchun 37-dars tokenizeri."""

import httpx
from tokenizers import Tokenizer

from ..storage import atomic_output

TOKENIZER_URL = "https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726/tokenizer.json"


def load_tokenizer(path):
    """37-darsdagi token hisoblagichni keshdan oling yoki belgilangan nusxani yuklang."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        response = httpx.get(TOKENIZER_URL, follow_redirects=True, timeout=60)
        response.raise_for_status()
        with atomic_output(path) as staged:
            staged.write_bytes(response.content)
            # Keshga yozishdan avval faylni tokenizer sifatida ochib tekshiramiz.
            tokenizer = Tokenizer.from_file(str(staged))
        return tokenizer
    return Tokenizer.from_file(str(path))
