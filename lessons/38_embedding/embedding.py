"""38-dars. UzEmbedder orqali o‘zbekcha savolga tegishli Uzum bandini topish."""

import argparse
from pathlib import Path

import numpy as np

from uzumbiznes_ai.embedding.encoder import DIMENSIONS, Encoder
from uzumbiznes_ai.paths import CORPUS, WORK_DIR
from uzumbiznes_ai.retrieval.index import Corpus, build_index, load_index
from uzumbiznes_ai.retrieval.search import SearchEngine


def demo(encoder: Encoder) -> None:
    """Lotincha savolni javob, boshqa mavzu va kirillcha savol bilan solishtiring."""
    question = "FBS buyurtmam qaytarildi. Mahsulotni qayerdan olib ketaman?"
    examples = [
        "Qaytarilgan FBS tovarini sotuvchi ombor sozlamalarida tanlagan joydan oladi.",
        "Mahsulot kartochkasiga sifatli fotosuratlar qo‘shing.",
        "ФБС бўйича қайтарилган товарни қаердан оламан?",
    ]
    vectors = encoder.encode([question, *examples])
    print(f"Savol: {question}")
    print(f"Matritsa shakli: {vectors.shape}")
    print("Savol vektoridagi dastlabki 6 qiymat:", np.round(vectors[0, :6], 4))
    for example, score in zip(examples, vectors[1:] @ vectors[0], strict=True):
        print(f"{score:.4f} | {example}")


def compare_texts(encoder: Encoder, texts: list[str]) -> None:
    """Har bir juftlikni bir marta ko‘rsating. Matn raqamlari 1 dan boshlanadi."""
    scores = encoder.compare(texts)
    print(f"Har bir vektorda {encoder.dimension} ta son.")
    for number, text in enumerate(texts, 1):
        print(f"{number}. {text}")
    for i, j in zip(*np.triu_indices(len(texts), k=1), strict=True):
        print(f"{i + 1} ↔ {j + 1} | {scores[i, j]:.4f}")


def main() -> None:
    """Namuna, indeks qurish va qidiruv buyruqlarini bir joyda boshqaring."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path, default=CORPUS / "chunks.jsonl")
    parser.add_argument("--index", type=Path)
    parser.add_argument("--device", choices=("cpu", "cuda"))
    parser.add_argument("--dim", type=int, choices=DIMENSIONS, default=1024)
    parser.add_argument("--offline", action="store_true", help="Modelni mahalliy keshdan yuklash.")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("namuna", help="Modelni to‘rtta kichik matnda sinash.")
    compare = commands.add_parser("taqqosla", help="O‘z matnlaringizni juftlab solishtirish.")
    compare.add_argument(
        "texts", nargs="+", metavar="MATN", help="Har bir matnni qo‘shtirnoqqa oling."
    )
    prepare = commands.add_parser("tayyorla", help="Chunk vektorlarini bir marta hisoblash.")
    prepare.add_argument("--batch-size", type=int, default=12)
    web = commands.add_parser("web", help="Brauzerda Uzum manbalaridan qidirish.")
    web.add_argument("--port", type=int, default=7860)
    web.add_argument(
        "--batch-size", type=int, default=12, help="Birinchi indeks uchun guruh hajmi."
    )
    query = commands.add_parser("sora", help="O‘zbekcha savolga eng yaqin chunklarni chiqarish.")
    query.add_argument("question")
    query.add_argument("--top-k", type=int, default=3)
    query.add_argument("--preview", type=int, default=550, help="Chiqadigan belgilar soni.")
    args = parser.parse_args()
    if args.action == "taqqosla" and (
        len(args.texts) < 2 or any(not text.strip() for text in args.texts)
    ):
        parser.error("Kamida ikkita bo‘sh bo‘lmagan matn kiriting.")
    if args.action == "sora" and (not args.question.strip() or args.top_k < 1 or args.preview < 0):
        parser.error("Savol bo‘sh bo‘lmasin, --top-k musbat va --preview manfiy bo‘lmasin.")
    if args.action in ("tayyorla", "web") and args.batch_size < 1:
        parser.error("--batch-size kamida 1 bo‘lsin.")
    if args.action == "web" and not 1 <= args.port <= 65535:
        parser.error("--port 1 dan 65535 gacha bo‘lsin.")

    index = args.index or WORK_DIR / f"uzum-vektorlar-{args.dim}.npz"
    try:
        if args.action == "namuna":
            demo(Encoder(args.dim, args.device, args.offline))
            return
        if args.action == "taqqosla":
            compare_texts(Encoder(args.dim, args.device, args.offline), args.texts)
            return

        corpus = Corpus.load(args.chunks)
        if args.action == "tayyorla" or (args.action == "web" and not index.exists()):
            encoder = Encoder(args.dim, args.device, args.offline)
            shape = build_index(
                corpus,
                encoder,
                index,
                args.batch_size,
                progress=lambda done, total: print(f"{done} / {total} chunk", flush=True),
            )
            print(f"{shape[0]} ta chunk × {shape[1]} ta son saqlandi: {index}")
            if args.action == "tayyorla":
                return
            vectors = load_index(index, corpus, Encoder.model_id, args.dim)
        else:
            # Eskirgan indeksni og‘ir modelni yuklashdan oldin aniqlaymiz.
            vectors = load_index(index, corpus, Encoder.model_id, args.dim)
            encoder = Encoder(args.dim, args.device, args.offline)

        engine = SearchEngine(encoder, corpus, vectors)
        if args.action == "web":
            from uzumbiznes_ai.web.app import serve

            serve(engine, args.port)
            return

        hits = engine.ask(args.question, args.top_k)
        print(f"Savol: {args.question}")
        print(f"Savol vektori: ({args.dim},) | chunklar matritsasi: {vectors.shape}")
        for position, hit in enumerate(hits, 1):
            print(f"\n{position}. {hit.score:.4f} | {hit.chunk_id} | {hit.heading}")
            print(hit.source_url)
            if args.preview:
                print(hit.text[: args.preview] + ("…" if len(hit.text) > args.preview else ""))
    except FileNotFoundError as error:
        parser.exit(
            1, f"Fayl topilmadi: {error.filename}. 37-dars va tayyorla qadamini tekshiring.\n"
        )
    except (OSError, RuntimeError, ValueError, KeyError) as error:
        parser.exit(1, f"Amal bajarilmadi: {error}\n")


if __name__ == "__main__":
    main()
