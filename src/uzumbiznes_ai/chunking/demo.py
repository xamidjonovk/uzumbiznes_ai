"""37-darsdagi tarif jadvali misoli."""

from .split import fixed_windows, section_chunks, units_as_text


def show_demo(sections, tokenizer, budget):
    """Bitta qaytarish jadvalini oddiy belgi oynasi va tuzilmali chunk bilan solishtiring."""
    example = next(
        (
            section
            for section in sections
            if section["source_id"] == "manual-07"
            and "saqlash va yig" in " ".join(section["heading_path"]).lower()
            and any(unit["kind"] == "row" for unit in section["units"])
        ),
        None,
    )
    if not example:
        raise ValueError(
            "Qaytarish tariflari bo‘limi topilmadi. Manba tahriri o‘zgargan bo‘lishi mumkin."
        )
    row_index = next(i for i, unit in enumerate(example["units"]) if unit["kind"] == "row")
    demo_units = example["units"][max(0, row_index - 2) : row_index + 4]
    # Xom ko‘rinishda izoh va jadval alohida turadi. Oddiy kesuvchi ularni bog‘lamaydi.
    content = "\n\n".join(
        " | ".join(cell["value"] for cell in unit["cells"])
        if unit["kind"] == "row"
        else units_as_text(unit)
        for unit in demo_units
    )
    print(f"Manba: {example['url']}")
    print("\n1. Belgidan kesish. Oyna o‘zi qaysi bo‘limga tegishliligini bilmaydi.\n")
    for i, part in enumerate(fixed_windows(content), 1):
        if i > 4:
            break
        print(f"[Oyna {i}] {part!r}")
    print("\n2. Tuzilma bo‘yicha. Shu jadval kirgan bo‘lakni ko‘ring.\n")
    chunks = section_chunks(example, 1, tokenizer, budget)
    table = next(chunk for chunk in chunks if row_index + 1 in chunk["source_units"])
    print(table["text"])
    print(f"\n{table['tokens']} token | chegara {budget} token | {table['source_url']}")
