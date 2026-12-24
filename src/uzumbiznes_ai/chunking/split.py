"""Jadvaldagi sarlavha va qiymatlarni birga saqlaydigan chunking."""

import re

SENTENCES = re.compile(r"(?<=[.!?])\s+(?=[A-ZА-ЯЁЎҚҒҲ])")


def units_as_text(unit):
    """Sarlavhasiz yolg‘iz raqam qolmasligi uchun ustun va qiymatni juftlaymiz."""
    if unit["kind"] == "row":
        fields = " | ".join(f"{cell['label']} = {cell['value']}" for cell in unit["cells"])
        return f"{unit['context']}\n{fields}" if unit["context"] else fields
    if unit["kind"] == "list":
        return "\n".join(unit["lines"])
    return unit["text"]


def fixed_windows(text, size=220, overlap=20):
    """Taqqoslash uchun oddiy belgi oynasi. Tuzilma haqida hech narsa bilmaydi."""
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("0 <= overlap < size bo‘lishi kerak")
    for start in range(0, len(text), size - overlap):
        yield text[start : start + size]
        if start + size >= len(text):
            break


def split_sentence_words(text, fits):
    """Bitta uzun gapni avval so‘z chegarasida bo‘lamiz."""
    remainder = text.strip()
    while remainder:
        if fits(remainder):
            yield remainder
            return
        # Budjet ichiga sig‘adigan kesimni topamiz. Har safar haqiqiy tokenizer o‘lchaydi.
        start, end = 1, len(remainder) - 1
        best = 0
        while start <= end:
            middle = (start + end) // 2
            if fits(remainder[:middle]):
                best, start = middle, middle + 1
            else:
                end = middle - 1
        if not best:
            raise ValueError("Bitta belgi ham budjetga sig‘madi")
        word_boundary = remainder.rfind(" ", 0, best + 1)
        cut = word_boundary if word_boundary > best // 2 else best
        yield remainder[:cut].strip()
        remainder = remainder[cut:].lstrip()


def split_text(text, fits):
    """Matn sig‘masa avval gap, so‘ng so‘z chegaralaridan foydalaning."""
    if fits(text):
        yield text
        return
    for sentence in SENTENCES.split(text):
        yield from split_sentence_words(sentence, fits)


def row_fragments(unit, fits):
    """Odatda bitta satr ajralmaydi. U haddan uzun bo‘lsa, ustun yorlig‘i takrorlanadi."""
    whole = units_as_text(unit)
    if fits(whole):
        yield whole, False
        return

    first = unit["cells"][0]
    row_id = f"Satr: {first['label'][:80]} = {first['value'][:110]}"
    context = unit["context"][:190]
    for cell in unit["cells"]:
        label = f"{context}\n{row_id}\n{cell['label'][:90]} = ".strip()
        if not fits(label):
            label = f"{row_id}\n{cell['label'][:70]} ="
        if not fits(label + " a"):
            label = f"{cell['label'][:35]} ="
        for part in split_text(cell["value"], lambda text, prefix=label: fits(f"{prefix} {text}")):
            yield f"{label} {part}", True


def pieces(unit, fits):
    """Birlikning turiga qarab matn, ro‘yxat yoki jadval satrini bo‘ling."""
    if unit["kind"] == "row":
        yield from row_fragments(unit, fits)
    elif unit["kind"] == "list":
        if fits(units_as_text(unit)):
            yield units_as_text(unit), False
        else:
            # Bo‘lingan ro‘yxatda raqamlar qayta boshlanmaydi.
            for line in unit["lines"]:
                yield from ((part, True) for part in split_text(line, fits))
    else:
        text = units_as_text(unit)
        yield from ((part, part != text) for part in split_text(text, fits))


def section_prefix(section, fits_prefix):
    """Har yangi chunk boshiga sig‘adigan sarlavha yo‘lini tanlang."""
    # To‘liq yo‘l metama’lumotda qoladi. Qidiriladigan matnga eng yaqin sarlavhalar kiradi.
    path = section["heading_path"][-2:]
    label = " › ".join(dict.fromkeys([section["title"], *path]))
    if section["published"]:
        label += f" | Manba sanasi: {section['published']}"
    if fits_prefix(label):
        return label
    return next(split_sentence_words(label, fits_prefix))


def section_chunks(section, section_number, tokenizer, budget):
    """Bitta bo‘limni token chegarasida bo‘ling. Har bo‘lakda manba va birlik raqamlarini saqlang."""

    def count(text):
        # 37-darsdagi o‘lchovga E5 prefiksi va maxsus tokenlar ham kiradi.
        return len(tokenizer.encode("passage: " + text).ids)

    prefix = section_prefix(section, lambda text: count(text) <= min(110, budget // 3))

    def body_for(parts):
        return prefix + "\n\n" + "\n\n".join(parts)

    def fits(text):
        return count(body_for([text])) <= budget

    output, texts, unit_ids, kinds, continuation = [], [], [], [], False

    def flush():
        nonlocal continuation
        if not texts:
            return
        text = body_for(texts)
        chunk_index = len(output) + 1
        identifier = f"{section['source_id']}:{section_number}:{chunk_index}"
        n = count(text)
        if n > budget:
            raise ValueError(f"{identifier}: {n} token, chegara {budget}")
        output.append(
            {
                "id": identifier,
                "text": text,
                "tokens": n,
                "tokenizer": "multilingual-e5-small",
                "lang": section["lang"],
                "source_id": section["source_id"],
                "source_url": section["url"],
                "source_sha256": section["source_sha256"],
                "source_kind": section["kind"],
                "heading_path": section["heading_path"],
                "published": section["published"],
                "chunk_in_section": chunk_index,
                "source_units": list(dict.fromkeys(unit_ids)),
                "unit_kinds": list(dict.fromkeys(kinds)),
                "continuation": continuation,
                "related_links": section["links"],
            }
        )
        texts.clear()
        unit_ids.clear()
        kinds.clear()
        continuation = False

    for unit_id, unit in enumerate(section["units"], 1):
        for fragment, divided in pieces(unit, fits):
            # Jadval izohi avvalgi xatboshi sifatida shu chunkda bo‘lsa, uni takrorlamaymiz.
            # Yangi chunk ochilsa, satrning o‘zida kontekst yana saqlanishi shart.
            short = fragment
            context = unit.get("context", "")
            if (
                unit["kind"] == "row"
                and context
                and context in texts
                and fragment.startswith(context + "\n")
            ):
                short = fragment[len(context) + 1 :]
            if texts and count(body_for([*texts, short])) > budget:
                flush()
                short = fragment
            texts.append(short)
            unit_ids.append(unit_id)
            kinds.append(unit["kind"])
            continuation = continuation or divided
    flush()
    # Hech bir dastlabki birlik byudjet sababli tashlab ketilmasin.
    covered = {i for chunk in output for i in chunk["source_units"]}
    if covered != set(range(1, len(section["units"]) + 1)):
        raise ValueError(f"Bo‘limda birlik yo‘qoldi: {section_number}")
    return output
