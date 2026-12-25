"""38-darsdagi UzEmbedder ballarini takrorlash. Loyiha ildizidan ishga tushiring."""

import json

import httpx
import numpy as np

from uzumbiznes_ai.embedding.encoder import DIMENSIONS, Encoder
from uzumbiznes_ai.paths import WORK_DIR

DATA = "https://huggingface.co/datasets/mteb/belebele/resolve/main/data"


def load_rows(language: str) -> list[dict]:
    """Har tilning savol va matnlarini bir marta yuklaymiz."""
    path = WORK_DIR / "belebele" / f"{language}.jsonl"
    if not path.exists():
        response = httpx.get(f"{DATA}/{path.name}", follow_redirects=True, timeout=60)
        response.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(response.content)
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def evaluate(encoder: Encoder, language: str) -> None:
    """Bir tildagi har bir savolga tegishli parchaning o‘rnini hisoblaymiz."""
    passages = {}
    questions = {}
    for row in load_rows(language):
        passages.setdefault(row["link"], row["flores_passage"])
        questions[row["question"]] = row["link"]
    if len(questions) != 900 or len(passages) != 488:
        raise ValueError(f"{language}: 900 ta savol va 488 ta parcha kutilgan edi.")

    texts = [*passages.values(), *questions]
    batches = [encoder.encode(texts[i : i + 32]) for i in range(0, len(texts), 32)]
    vectors = np.concatenate(batches)
    targets = np.array(list(questions.values()))
    for dimension in DIMENSIONS:
        # Har o‘lcham uchun modelni qayta ishga tushirmaymiz.
        short = vectors[:, :dimension]
        unit = short / np.linalg.norm(short, axis=1, keepdims=True)
        scores = unit[len(passages) :] @ unit[: len(passages)].T
        ordered = np.argsort(-scores, axis=1, kind="stable")
        matches = np.array(list(passages))[ordered] == targets[:, None]
        ranks = matches.argmax(axis=1) + 1

        # Bitta to‘g‘ri javob bor. 1-o‘rin 1 ball, 2-o‘rin 1/log2(3) ball beradi.
        points = np.where(ranks <= 10, 1 / np.log2(ranks + 1), 0)
        print(
            f"{language} | {dimension} | 1-o‘rinda: {(ranks == 1).sum()}/900 | "
            f"nDCG@10: {points.mean() * 100:.2f}"
        )


if __name__ == "__main__":
    model = Encoder()
    for code in ("uzn_Latn", "rus_Cyrl", "eng_Latn"):
        evaluate(model, code)
