"""UzEmbedder modeli bilan matnni normallangan vektorga aylantirish."""

from collections.abc import Sequence

import numpy as np
import torch
from numpy.typing import NDArray
from transformers import AutoModel, AutoTokenizer

from ..paths import WORK_DIR

MODEL_ID = "Dkmitc/uz-embedder-568m"
REVISION = "3fd9b37a5b9dbf6d72dd628d4c08a3accbe12a21"
DIMENSIONS = (1024, 512, 256)


class Encoder:
    """Savol va chunk uchun bitta model nusxasi va bitta o‘lchamni ishlatamiz.

    Modelning to‘liq chiqishi 1024 o‘lchamli. Matryoshka usulida dastlabki
    512 yoki 256 koordinatani olib, uzunlikni yana 1 ga keltirish mumkin.
    """

    model_id = f"{MODEL_ID}@{REVISION}"

    def __init__(self, dimension: int = 1024, device: str | None = None, offline: bool = False):
        """Modelni bir marta yuklang. Internet o‘chiq bo‘lsa, keshdan foydalaning."""
        if dimension not in DIMENSIONS:
            raise ValueError(f"Vektor o‘lchamini tanlang: {DIMENSIONS}")
        self.dimension = dimension
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        if self.device == "cuda" and not torch.cuda.is_available():
            raise ValueError("CUDA qurilmasi topilmadi. --device cpu bilan ishlating.")
        use_bfloat = self.device == "cuda" and torch.cuda.is_bf16_supported()
        options = {
            "revision": REVISION,
            "local_files_only": offline,
            "cache_dir": WORK_DIR / "hub",
            "token": False,
        }
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, **options)
        self.model = (
            AutoModel.from_pretrained(
                MODEL_ID,
                dtype=torch.bfloat16 if use_bfloat else torch.float32,
                use_safetensors=True,
                use_kernels=False,
                **options,
            )
            .to(self.device)
            .eval()
        )

    @torch.inference_mode()
    def encode(self, texts: Sequence[str]) -> NDArray[np.float32]:
        """Har matnga bitta vektor qaytaring. Natija shakli (matnlar soni, o‘lcham).

        UzEmbedder savolga ham, hujjatga ham prefiks talab qilmaydi.
        CLS poolingda transformer chiqishidagi birinchi token qatorini olamiz.
        """
        if isinstance(texts, str) or not texts or any(not text.strip() for text in texts):
            raise ValueError("Kamida bitta bo‘sh bo‘lmagan matn kerak.")
        batch = self.tokenizer(
            list(texts), padding=True, truncation=False, return_tensors="pt", verbose=False
        )
        limit = self.tokenizer.model_max_length
        if batch["input_ids"].shape[1] > limit:
            raise ValueError(f"Matn {limit} tokendan oshdi. Chunk yoki savolni qisqartiring.")

        # Uch o‘q: matn, token, koordinata. 0 — matn boshidagi <s> tokeni.
        states = self.model(**batch.to(self.device)).last_hidden_state
        vectors = states[:, 0, : self.dimension].float()
        lengths = torch.linalg.vector_norm(vectors, dim=1, keepdim=True)
        if not torch.isfinite(lengths).all() or torch.any(lengths == 0):
            raise ValueError("Model yaroqsiz vektor qaytardi.")
        return (vectors / lengths).cpu().numpy()

    def compare(self, texts: Sequence[str]) -> NDArray[np.float32]:
        """Har bir juft matn uchun kosinus o‘xshashligi. [i, j] — i va j matnlar bali."""
        if isinstance(texts, str) or len(texts) < 2:
            raise ValueError("Taqqoslash uchun kamida ikkita matn kerak.")
        vectors = self.encode(texts)
        # encode() har bir qator uzunligini 1 ga keltirgan. @ — skalyar ko‘paytma.
        return vectors @ vectors.T
