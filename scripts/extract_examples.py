#!/usr/bin/env python3
"""Extract prompt examples from README_en.md into a structured JSON gallery dataset.

Usage: python3 scripts/extract_examples.py [--source README_en.md] [--out gallery/data.json]
"""
import argparse
import html
import json
import re
from pathlib import Path

HEADER_RE = re.compile(
    r'^###\s+(?:Case|Example)\s+(?P<num>\d+):\s*'
    r'(?:\[(?P<title_linked>[^\]]+)\]\((?P<title_url>[^)]+)\)|(?P<title_plain>[^(]+?))\s*'
    r'\(by\s*\[@?(?P<author>[^\]]+)\]\((?P<author_url>[^)]*)\)\)',
    re.MULTILINE,
)
IMG_TAG_RE = re.compile(r'<img\s+([^>]*)>')
ATTR_RE = re.compile(r'(\w+)="([^"]*)"')
PROMPT_RE = re.compile(r'\*\*Prompt:?\*\*\s*```[^\n]*\n(?P<prompt>.*?)```', re.DOTALL)
SECTION_RE = re.compile(r'^##\s+(?P<name>.+)$', re.MULTILINE)


def find_section(pos, sections):
    name = "Uncategorized"
    for sec_pos, sec_name in sections:
        if sec_pos <= pos:
            name = sec_name
        else:
            break
    return name


def extract(source_path: Path):
    text = source_path.read_text(encoding="utf-8")
    sections = [(m.start(), m.group("name").strip()) for m in SECTION_RE.finditer(text)]

    header_matches = list(HEADER_RE.finditer(text))
    entries = []
    for i, m in enumerate(header_matches):
        start = m.end()
        end = header_matches[i + 1].start() if i + 1 < len(header_matches) else len(text)
        block = text[start:end]

        title = (m.group("title_linked") or m.group("title_plain") or "").strip()
        source_url = m.group("title_url") or ""
        author = m.group("author").strip()
        author_url = m.group("author_url") or ""

        images = []
        for tag in IMG_TAG_RE.finditer(block):
            attrs = dict(ATTR_RE.findall(tag.group(1)))
            if "src" in attrs:
                images.append({"src": attrs["src"], "alt": html.unescape(attrs.get("alt", ""))})

        prompt_match = PROMPT_RE.search(block)
        prompt = prompt_match.group("prompt").strip() if prompt_match else ""

        entries.append(
            {
                "id": int(m.group("num")),
                "section": find_section(m.start(), sections),
                "title": title,
                "source_url": source_url,
                "author": author,
                "author_url": author_url,
                "images": images,
                "prompt": prompt,
            }
        )
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="README_en.md", type=Path)
    parser.add_argument("--out", default="gallery/data.json", type=Path)
    args = parser.parse_args()

    entries = extract(args.source)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Extracted {len(entries)} examples from {args.source} -> {args.out}")


if __name__ == "__main__":
    main()
