"""Uzum sotuvchilari kanalidagi ochiq e’lonlarni ajratish."""

import re

from bs4 import BeautifulSoup

from .html import compact, useful_links

CYRILLIC = re.compile("[А-Яа-яЁёЎўҚқҒғҲҳ]")


def news_sections(html):
    """Ochiq e’lonlarni ajrating va keyingi sahifa uchun eng eski post ID’sini qaytaring."""
    soup = BeautifulSoup(html, "html.parser")
    posts, ids = [], []
    for post in soup.select(".tgme_widget_message[data-post]"):
        identifier = post["data-post"].rsplit("/", 1)[-1]
        if not identifier.isdecimal():
            continue
        ids.append(int(identifier))
        body = post.select_one(".tgme_widget_message_text")
        clock = post.select_one("time[datetime]")
        if not body or not clock:
            continue
        paragraphs = [
            compact(p) for p in body.get_text("\n", strip=True).splitlines() if compact(p)
        ]
        text = " ".join(paragraphs)
        # O‘zbekcha postlarni tanlaymiz. Ruscha tarjima xom HTMLda turadi.
        if len(text) < 80 or len(CYRILLIC.findall(text)) > len(text) * 0.12:
            continue
        url = f"https://t.me/MarketplaceUzum/{identifier}"
        posts.append(
            {
                "source_id": f"yangilik-{identifier}",
                "kind": "e’lon",
                "lang": "uz",
                "title": "Uzum Sotuvchilari",
                "heading_path": [paragraphs[0][:160]],
                "url": url,
                "anchor": "",
                "published": clock["datetime"][:10],
                "links": useful_links(body, url),
                "units": [{"kind": "text", "text": text} for text in paragraphs],
            }
        )
    return posts, min(ids, default=None)
