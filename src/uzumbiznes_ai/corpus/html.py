"""HTML ichidagi sarlavha, xatboshi, ro‘yxat va jadval tuzilmasini o‘qish."""

from urllib.parse import quote, urljoin, urlsplit

from bs4 import BeautifulSoup, NavigableString, Tag

HEADINGS = {f"h{n}" for n in range(1, 7)}
BLOCK_TAGS = {"p", "ul", "ol", "table", "pre", "blockquote", "dl"}
IGNORE_TAGS = {"script", "style", "nav", "footer", "button", "noscript", "svg"}
HOSTS = {
    "seller.uzum.uz",
    "t.me",
    "docs.google.com",
    "academy.uzum.uz",
    "my.soliq.uz",
    "my3.soliq.uz",
    "tasnif.soliq.uz",
}


def compact(text):
    """Ko‘rinmas belgilar va takroriy bo‘shliqlarni olib tashlang."""
    return " ".join(text.replace("\u200b", "").split())


def visible(tag):
    """HTML elementdan ekranda ko‘rinadigan matnni oling."""
    return compact(tag.get_text(" ", strip=True))


def trusted_link(base, href):
    """Nisbiy manzilni yeching va ruxsat etilgan HTTPS domenlarini tekshiring."""
    url = urljoin(base, href)
    parts = urlsplit(url)
    return (
        url if parts.scheme == "https" and parts.hostname in HOSTS and not parts.username else None
    )


def useful_links(node, url):
    """Bir xil manzil bir necha marta kelsa, bitta havolani saqlang."""
    return list(
        {
            href: {"url": href, "title": visible(link)}
            for link in node.select("a[href]")
            if not link["href"].startswith("#")
            if (href := trusted_link(url, link["href"])) and visible(link)
        }.values()
    )


def traverse(node):
    """Tuzilma ichida yuramiz. Jadval yoki ro‘yxat topilsa uni butunlay olamiz."""
    for child in node.children:
        if isinstance(child, NavigableString):
            if (text := compact(str(child))) and text != "​":
                yield text
        elif child.name in HEADINGS | BLOCK_TAGS:
            yield child
        elif child.name not in IGNORE_TAGS:
            yield from traverse(child)


def table_grid(table):
    """rowspan va colspanni katak koordinatalarida yoyamiz."""
    grid = {}
    rows = table.find_all("tr")
    for r, row in enumerate(rows):
        column = 0
        for cell in row.find_all(["td", "th"], recursive=False):
            while (r, column) in grid:
                column += 1
            text = visible(cell)
            height = min(int(cell.get("rowspan", 1)), len(rows) - r)
            width = min(int(cell.get("colspan", 1)), 60)
            for i in range(r, r + max(1, height)):
                for j in range(column, column + max(1, width)):
                    grid[i, j] = text
            column += max(1, width)
    width = max((c + 1 for _, c in grid), default=0)
    return rows, [[grid.get((r, c), "") for c in range(width)] for r in range(len(rows))]


def table_units(table, context):
    """Sarlavha qatorlarini ustunlarga bog‘lang. Har ma’lumot satriga izohni ham qo‘shing."""
    rows, grid = table_grid(table)
    header_count = 0
    for tr in rows:
        cells = tr.find_all(["th", "td"], recursive=False)
        if tr.find_parent("thead") or (cells and all(c.name == "th" for c in cells)):
            header_count += 1
        else:
            break
    headers = []
    if grid and header_count:
        for column in range(len(grid[0])):
            names = dict.fromkeys(row[column] for row in grid[:header_count] if row[column])
            headers.append(" / ".join(names))
    caption = table.find("caption")
    label = visible(caption) if caption else context
    for values in grid[header_count:]:
        if not any(values):
            continue
        cells = []
        for i, value in enumerate(values):
            if value:
                name = headers[i] if i < len(headers) and headers[i] else f"{i + 1}-ustun"
                cells.append({"label": name, "value": value})
        yield {"kind": "row", "context": label, "cells": cells}


def list_lines(node, depth=0):
    """Ichma-ich punktning raqami va qaysi punktga qarashini saqlaymiz."""
    ordered = node.name == "ol"
    first = int(node.get("start", 1)) if ordered else 1
    result = []
    for n, item in enumerate(node.find_all("li", recursive=False), first):
        body = compact(
            " ".join(
                str(x) if isinstance(x, NavigableString) else visible(x)
                for x in item.children
                if not isinstance(x, Tag) or x.name not in {"ul", "ol"}
            )
        )
        if body:
            result.append(f"{'  ' * depth}{str(n) + '.' if ordered else '•'} {body}")
        for child in item.find_all(["ul", "ol"], recursive=False):
            result.extend(list_lines(child, depth + 1))
    return result


def source_sections(html, source):
    """HTML sarlavhalaridan bo‘lim chegaralarini va manbaga qaytish havolalarini tiklang."""
    page = BeautifulSoup(html, "html.parser")
    main = page.select_one(source["selector"])
    if main is None:
        raise ValueError("Kutilgan asosiy matn topilmadi")
    for tag in main.select(
        "a.header-anchor, .seller-story-card__content, script, style, nav, footer"
    ):
        tag.decompose()
    title = visible(main.find("h1") or page.title or main)
    if not title or len(title) > 240:
        raise ValueError("Manbaning sarlavhasi topilmadi")
    heading_path = {}
    anchor, units, links, sections = "", [], [], []
    last_paragraph = ""

    def flush():
        if units:
            sections.append(
                {
                    "source_id": source["id"],
                    "title": title,
                    "heading_path": list(heading_path.values()),
                    "url": source["url"] + (f"#{quote(anchor, safe='-_.')}" if anchor else ""),
                    "anchor": anchor,
                    "kind": source["kind"],
                    "lang": "uz",
                    "published": source.get("effective", ""),
                    "links": list({link["url"]: link for link in links}.values()),
                    "units": list(units),
                }
            )
            units.clear()
            links.clear()

    for piece in traverse(main):
        if isinstance(piece, str):
            last_paragraph = piece
            units.append({"kind": "text", "text": piece})
            continue
        if piece.name in HEADINGS:
            flush()
            level = int(piece.name[1])
            heading_path = {n: h for n, h in heading_path.items() if n < level}
            if text := visible(piece):
                heading_path[level] = text
            anchor = piece.get("id", "")
            last_paragraph = ""
            continue
        links.extend(useful_links(piece, source["url"]))
        if piece.name == "table":
            units.extend(table_units(piece, last_paragraph))
        elif piece.name in {"ul", "ol"}:
            if lines := list_lines(piece):
                units.append({"kind": "list", "lines": lines})
        elif text := visible(piece):
            units.append({"kind": "text", "text": text})
            last_paragraph = text
    flush()
    if sum(len(s["units"]) for s in sections) < 2:
        raise ValueError("Yetarli matn birliklari topilmadi")
    return sections
