#!/usr/bin/env python3
"""Build assets/search-index.json from the articles in articles/.

Run from anywhere:  python3 tools/build-index.py
Re-run after adding or editing an article, before committing.
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.description = ""
        self.tags = []
        self.date = ""
        self.text = []
        self._in_h1 = False
        self._in_article = False
        self._in_tag = False
        self._in_meta = False
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "") or ""
        if tag == "meta" and a.get("name") == "description":
            self.description = a.get("content", "")
        elif tag == "article":
            self._in_article = True
        elif tag == "h1" and self._in_article:
            self._in_h1 = True
        elif tag == "span" and "tag" in cls.split():
            self._in_tag = True
        elif tag == "p" and "meta" in cls.split() and self._in_article:
            self._in_meta = True
        elif tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag == "article":
            self._in_article = False
        elif tag == "h1":
            self._in_h1 = False
        elif tag == "span":
            self._in_tag = False
        elif tag == "p":
            self._in_meta = False
        elif tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_h1:
            self.title += data
        elif self._in_tag:
            self.tags.append(data.strip())
        elif self._in_meta:
            self.date += data
        elif self._in_article:
            self.text.append(data)


def main():
    entries = []
    for path in sorted((ROOT / "articles").glob("*.html")):
        if path.name == "index.html":
            continue
        p = ArticleParser()
        p.feed(path.read_text(encoding="utf-8"))
        body = re.sub(r"\s+", " ", " ".join(p.text)).strip()
        date = re.sub(r"\s+", " ", p.date).strip()
        entries.append({
            "title": p.title.strip(),
            "url": f"/articles/{path.name}",
            "description": p.description,
            "tags": [t for t in p.tags if t],
            "date": date,
            "body": body,
        })
    out = ROOT / "assets" / "search-index.json"
    out.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Indexed {len(entries)} articles -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
