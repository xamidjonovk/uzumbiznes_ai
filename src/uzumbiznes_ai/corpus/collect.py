"""Uzum sahifalarini yuklash va bo‘limlar korpusini yaratish."""

import argparse
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

import httpx

from ..paths import CORPUS
from ..storage import atomic_output, write_json, write_jsonl
from .html import source_sections
from .news import news_sections
from .sources import CHAPTERS, CSV_SOURCES, FAQ, FEES, MANUAL, NEWS, OFFER, SELLER
from .tariffs import csv_sections


def download(output: Path, news_pages: int) -> None:
    """Asl nusxalarni saqlang va ulardan qidiruvga tayyor bo‘limlarni ajrating.

    Har bo‘limga uni hosil qilgan faylning SHA-256 izi biriktiriladi.
    Barcha manbalar o‘qilgach, bo‘limlar va manifest yangilanadi.
    """
    raw = output / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    sections, manifest = [], []
    now = datetime.now(UTC).isoformat(timespec="seconds")

    def fetch(url, name, document_type, fallback=None):
        """Bitta manbani yuklang va fayl ma’lumotlarini manifestga qo‘shing."""
        try:
            response = client.get(url)
            response.raise_for_status()
        except httpx.HTTPError:
            if not fallback:
                raise
            # Google Sheets eksport havolasi eskirsa, o‘sha varaqni CSV sifatida o‘qiymiz.
            url = fallback
            response = client.get(url)
            response.raise_for_status()
        data = response.content
        # Raw faylni o‘zgartirmay saqlaymiz. SHA orqali qaysi nusxa ishlatilganini bilamiz.
        digest = sha256(data).hexdigest()
        destination = raw / f"{digest[:12]}-{name}"
        with atomic_output(destination) as staged:
            staged.write_bytes(data)
        manifest.append(
            {
                "url": url,
                "path": destination.relative_to(output).as_posix(),
                "sha256": digest,
                "bytes": len(data),
                "retrieved_at": now,
                "kind": document_type,
            }
        )
        return data, digest

    def add(rows, raw_digest):
        """Ajratilgan bo‘limlarni ularning asl nusxasi bilan bog‘lang."""
        sections.extend(dict(section, source_sha256=raw_digest) for section in rows)

    with httpx.Client(timeout=20, follow_redirects=True) as client:
        for index, chapter in enumerate(CHAPTERS, 1):
            url = MANUAL + chapter
            html, digest = fetch(url, f"uzum-qollanma-{index:02}.html", "qo‘llanma")
            add(
                source_sections(
                    html,
                    dict(url=url, id=f"manual-{index:02}", kind="qo‘llanma", selector=".vp-doc"),
                ),
                digest,
            )
        for url, doc_id, kind, selector in (
            (OFFER, "oferta", "oferta", ".vp-doc"),
            (FAQ, "sotuvchi-faq", "boshlash", "main.landing__main"),
            (f"{SELLER}/news/201?lang=uz", "tarif-eloni", "e’lon", ".news-article__content"),
        ):
            html, digest = fetch(url, f"{doc_id}.html", kind)
            add(
                source_sections(html, dict(url=url, id=doc_id, kind=kind, selector=selector)),
                digest,
            )
        for doc_id, sheet, gid, title, effective in CSV_SOURCES:
            base = f"https://docs.google.com/spreadsheets/d/{sheet}"
            export = base + "/export?format=csv" + (f"&gid={gid}" if gid else "")
            human_url = base + "/edit" + (f"?gid={gid}#gid={gid}" if gid else "")
            alternative = base + "/gviz/tq?tqx=out:csv&headers=0" + (f"&gid={gid}" if gid else "")
            data, digest = fetch(export, f"{doc_id}.csv", "tarif jadvali", alternative)
            add(csv_sections(data, doc_id, human_url, title, effective), digest)
        # Kalkulyator namunaviy qiymatlarga ega. Uni misol sifatida saqlaymiz.
        calculator = (
            f"https://docs.google.com/spreadsheets/d/{FEES}/export?format=csv&gid=524543865"
        )
        fetch(
            calculator,
            "tarif-kalkulyatori-namuna.csv",
            "hisoblash namunasi",
            f"https://docs.google.com/spreadsheets/d/{FEES}/gviz/tq?tqx=out:csv&headers=0&gid=524543865",
        )
        before, seen = None, set()
        for i in range(news_pages):
            url = NEWS + (f"?before={before}" if before else "")
            html, digest = fetch(url, f"uzum-elonlari-{i + 1:02}.html", "e’lon arxivi")
            posts, cursor = news_sections(html)
            add([post for post in posts if post["source_id"] not in seen], digest)
            seen.update(post["source_id"] for post in posts)
            if not cursor or (before and cursor >= before):
                break
            before = cursor

    write_jsonl(output / "sections.jsonl", sections)
    metadata = {"retrieved_at": now, "files": manifest, "sections": len(sections)}
    write_json(output / "manifest.json", metadata)
    print(f"{len(manifest)} ta xom fayl va {len(sections)} ta bo‘lim saqlandi: {output}")


def main() -> None:
    """37-dars uchun manbalarni yuklash buyrug‘ini bajarish."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=CORPUS)
    parser.add_argument("--news-pages", type=int, choices=range(0, 6), default=4)
    args = parser.parse_args()
    try:
        download(args.output.resolve(), args.news_pages)
    except (httpx.HTTPError, OSError, ValueError) as error:
        parser.exit(1, f"Manbalarni yuklashda xato: {error}\n")
