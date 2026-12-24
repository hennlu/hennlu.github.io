#!/usr/bin/env python3
"""Check HTML, local destinations, translated publication lists and asset versions.

Run from any directory. --refresh-assets updates cache keys before validation.
Dependencies: python -m pip install -r _maintenance/requirements.txt
"""
from __future__ import annotations

import argparse
import hashlib
import posixpath
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

import html5lib
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ("styles.css", "assets/mathjax-config.js")


def git_paths(*args):
    result = subprocess.check_output(["git", "-C", str(ROOT), *args])
    return {p.decode() for p in result.split(b"\0") if p}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-assets", action="store_true")
    args = parser.parse_args()
    versions = {
        path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:12]
        for path in ASSETS
    }
    pages = sorted(p for p in ROOT.glob("*.html") if not p.name.startswith("google"))
    if args.refresh_assets:
        for page in pages:
            text = page.read_text(encoding="utf-8")
            for path, version in versions.items():
                text = re.sub(
                    rf'((?:href|src)="){re.escape(path)}(?:\?[^\"]*)?(\")',
                    lambda match: match[1] + path + "?v=" + version + match[2],
                    text,
                )
            page.write_text(text, encoding="utf-8")

    # Git tracks downloads even in a sparse checkout; unstaged deletions do not count.
    available = git_paths("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    available -= git_paths("diff", "--name-only", "--diff-filter=D", "-z")
    # Jekyll removes the empty front matter before serving the two homepages.
    sources = {p.name: p.read_text().removeprefix("---\n---\n") for p in pages}
    documents = {name: BeautifulSoup(source, "html5lib") for name, source in sources.items()}
    errors = []
    references = 0
    for page in pages:
        name, soup = page.name, documents[page.name]
        html = html5lib.HTMLParser()
        html.parse(sources[name])
        errors.extend(f"{name}: HTML {line}:{col} {code}" for (line, col), code, _ in html.errors)
        for selector in ("html[lang]", "meta[charset]", 'meta[name="viewport"]', "title", "h1", "#global"):
            if not soup.select_one(selector):
                errors.append(f"{name}: missing {selector}")
        if len(soup.find_all("h1")) != 1:
            errors.append(f"{name}: expected one h1")
        ids = Counter(tag["id"] for tag in soup.select("[id]"))
        errors.extend(f"{name}: duplicate id {key}" for key, count in ids.items() if count > 1)
        for tag in soup.select("[style], style"):
            errors.append(f"{name}: presentation outside styles.css ({tag.name})")
        for img in soup.find_all("img"):
            if "alt" not in img.attrs:
                errors.append(f"{name}: image without alt text: {img.get('src')}")
        for tag in soup.select("a[href], img[src], script[src], link[href]"):
            attr = "href" if tag.has_attr("href") else "src"
            url = tag[attr]
            if not url.strip():
                errors.append(f"{name}: empty {attr}")
                continue
            if tag.name == "a" and not tag.get_text(strip=True) and not tag.find("img"):
                errors.append(f"{name}: empty link label: {url}")
            parsed = urlsplit(url)
            if parsed.scheme or parsed.netloc:
                continue
            references += 1
            target = posixpath.normpath(unquote(parsed.path)) if parsed.path else name
            if target not in available or target.startswith(("_archive/", "_maintenance/")):
                errors.append(f"{name}: missing local destination {url}")
            if parsed.fragment and target in documents:
                fragment = unquote(parsed.fragment)
                if not documents[target].find(id=fragment) and not documents[target].find(attrs={"name": fragment}):
                    errors.append(f"{name}: missing anchor {url}")
            if target in versions and parsed.query != "v=" + versions[target]:
                errors.append(f"{name}: stale asset version {url}")
        if not soup.select_one(f'link[href="styles.css?v={versions["styles.css"]}"]'):
            errors.append(f"{name}: missing shared stylesheet")

    def publications(name):
        return [a["href"] for a in documents[name].select('a[href^="https://arxiv.org/abs/"]')]

    if publications("index.html") != publications("index-fr.html"):
        errors.append("English/French publication order or identifiers differ")
    for error in errors:
        print(error)
    print(f"Checked {len(pages)} pages and {references} local references: {len(errors)} error(s).")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
