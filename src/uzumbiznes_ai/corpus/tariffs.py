"""Uzum tariflarining CSV ilovalarini o‘qish."""

import csv
import io

from .html import compact


def csv_sections(data, doc_id, url, title, effective):
    """CSV ustunlarini tarif qiymatlari bilan juftlang va satrlarni asosiy toifa bo‘yicha guruhlang."""
    rows = [
        [compact(cell) for cell in row] for row in csv.reader(io.StringIO(data.decode("utf-8-sig")))
    ]
    header_at = next(
        (i for i, row in enumerate(rows) if row and row[0] in {"Toifa (1-daraja)", "l1_name"}), None
    )
    if header_at is None:
        raise ValueError("Tarif jadvalining ustunlari tanilmadi")
    columns = rows[header_at]
    # Google Sheets gviz raqamli ustun sarlavhasini bo‘sh qaytarishi mumkin.
    if doc_id == "bepul-saqlash" and len(columns) >= 3 and not columns[2]:
        columns[2] = "Yangi stokda bepul saqlash muddati (kun)"
    if effective:
        columns = [
            "Toifa",
            "Quyi toifa",
            "3-daraja",
            "4-daraja",
            "O‘zgarishgacha komissiya (%)",
            "O‘zgarishdan keyingi komissiya (%)",
        ]
    groups = {}
    for row in rows[header_at + 1 :]:
        if not row or not row[0]:
            continue
        cells = [
            {"label": label, "value": value}
            for label, value in zip(columns, row, strict=False)
            if label and value
        ]
        groups.setdefault(row[0], []).append({"kind": "row", "context": title, "cells": cells})
    if not groups:
        raise ValueError(f"{doc_id}: tarif jadvalida ma’lumot topilmadi")
    return [
        {
            "source_id": doc_id,
            "title": title,
            "heading_path": [name],
            "url": url,
            "anchor": "",
            "kind": "tarif jadvali",
            "lang": "uz",
            "published": effective,
            "links": [],
            "units": units,
        }
        for name, units in groups.items()
    ]
