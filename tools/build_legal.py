"""Build the public legal JSON/HTML files and app fallback assets from content/.

Sources (edit these, never the generated files):
    content/imprint.json            one imprint for all apps and websites
    content/blocks.json             standard privacy sections shared by many
    content/apps/<slug>.json        one privacy policy per app or website
    content/kidcento.json           KidCento privacy policy (own format and layout)

Generated (do not edit):
    impressum[_<lang>].json/.html
    <slug>/datenschutz[_<lang>].json/.html    (only slugs listed in manifest.json)
    kidcento/<lang>/privacy|imprint.json/.html

Usage:
    python tools/build_legal.py                  # build everything
    python tools/build_legal.py --check          # report differences, write nothing
    python tools/build_legal.py --app scootkeeper --assets-dir ../ScootKeeper/assets/legal

The script uses only Python's standard library.
"""

from __future__ import annotations

import argparse
import html
import json
import shutil
import sys
from pathlib import Path

LEGAL = Path(__file__).resolve().parents[1]
CONTENT = LEGAL / "content"
LANGUAGES = ("de", "en", "es", "fr", "it", "pt")
KIDCENTO_STYLE = (
    "body{max-width:760px;margin:40px auto;padding:0 24px;background:#fff;color:#17212f;"
    "font:17px/1.65 system-ui,sans-serif}h1{line-height:1.2}h2{font-size:21px;margin-top:32px}"
    "p{overflow-wrap:anywhere}a{color:#174db6}nav{display:flex;gap:20px;flex-wrap:wrap}"
    "small{color:#4b5563}"
)


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def suffix(language: str) -> str:
    return "" if language == "de" else f"_{language}"


def app_slugs() -> list[str]:
    """Slugs listed in manifest.json; unlisted sources are drafts and are not built."""
    return sorted(
        slug for slug in load(LEGAL / "manifest.json")["apps"]
        if (CONTENT / "apps" / f"{slug}.json").is_file()
    )


def make_privacy(slug: str, language: str, blocks: dict) -> dict:
    app = load(CONTENT / "apps" / f"{slug}.json")
    meta = app["documents"][language]
    sections = []
    for number, item in enumerate(app["sections"], 1):
        if isinstance(item, str):
            if item not in blocks:
                raise SystemExit(f"{slug}: unknown block '{item}'")
            item = blocks[item]
        if language not in item:
            raise SystemExit(f"{slug}: section {number} has no '{language}' text")
        sections.append({"number": number, **item[language]})
    return {
        "schemaVersion": 1,
        "version": meta["version"],
        "language": language,
        "title": meta["title"],
        "app": app["name"],
        "stand": meta["stand"],
        "sections": sections,
    }


def render_json(document: dict) -> str:
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"


def render_html(document: dict, stylesheet: str, note: str) -> str:
    lang = document["language"]
    title = html.escape(document["title"])
    app = html.escape(document.get("app", ""))
    meta = f"{app} · " if app else ""
    meta += f"Stand: {html.escape(document.get('stand', document.get('updated', '')))}"
    body = "\n".join(
        f"<h2>{html.escape(item['heading'])}</h2>\n<p>"
        + html.escape(item["body"]).replace("\n", "<br>\n")
        + "</p>"
        for item in document["sections"]
    )
    return (
        "<!doctype html>\n"
        f'<html lang="{lang}">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="robots" content="noindex, nofollow, noarchive">\n'
        f'<title>{title}</title>\n<link rel="stylesheet" href="{stylesheet}">\n'
        "</head>\n<body>\n"
        f'<h1>{title}</h1>\n<p class="meta">{meta}</p>\n{body}\n'
        f'<p class="meta">{html.escape(note)}</p>\n'
        "</body>\n</html>\n"
    )


def render_kidcento(document: dict, language: str, page: str, source: dict) -> str:
    """One-line page in the KidCento layout."""
    other = "en" if language == "de" else "de"
    nav = source["nav"]
    title = html.escape(document["title"])
    sections = "".join(
        f"<section><h2>{html.escape(item['heading'])}</h2><p>"
        + html.escape(item["body"]).replace("\n", "<br>")
        + "</p></section>"
        for item in document["sections"]
    )
    if page == "privacy":
        hosting = source["webHosting"]
        sections += (
            f"<section><h2>{html.escape(hosting['heading'], quote=False)}</h2>"
            f"<p>{html.escape(hosting['body'], quote=False)}</p>"
            f'<p><a href="{hosting["linkUrl"]}">{html.escape(hosting["linkText"])}</a></p></section>'
        )
    return (
        f'<!doctype html><html lang="{language}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex, nofollow, noarchive">'
        f"<title>KidCento – {title}</title><style>{KIDCENTO_STYLE}</style></head><body>"
        f'<nav><a href="../{other}/{page}.html">{other.upper()}</a>'
        f'<a href="privacy.html">{nav["privacy"]}</a>'
        f'<a href="imprint.html">{nav["imprint"]}</a></nav>'
        f"<main><p>KidCento · Vardholt</p><h1>{title}</h1><small>{document['updated']}</small>"
        f"{sections}</main></body></html>"
    )


def outputs(slugs: list[str], with_imprint: bool):
    """Yields (path, text, parsed document or None) for every generated file."""
    blocks = load(CONTENT / "blocks.json")
    notes = load(CONTENT / "translation-notes.json")
    if with_imprint:
        imprint = load(CONTENT / "imprint.json")
        for language, document in imprint.items():
            name = f"impressum{suffix(language)}"
            yield LEGAL / f"{name}.json", render_json(document), document
            yield LEGAL / f"{name}.html", render_html(document, "style.css", notes[language]), None
        for language, source in load(CONTENT / "kidcento.json").items():
            folder = LEGAL / "kidcento" / language
            for page, document in (("privacy", source["privacy"]), ("imprint", imprint[language])):
                yield folder / f"{page}.json", render_json(document), document
                yield folder / f"{page}.html", render_kidcento(document, language, page, source), None
    for slug in slugs:
        for language in load(CONTENT / "apps" / f"{slug}.json")["documents"]:
            document = make_privacy(slug, language, blocks)
            name = f"datenschutz{suffix(language)}"
            yield LEGAL / slug / f"{name}.json", render_json(document), document
            yield LEGAL / slug / f"{name}.html", render_html(document, "../style.css", notes[language]), None


def main() -> None:
    parser = argparse.ArgumentParser(description="Build legal texts from content/.")
    parser.add_argument("--app", choices=app_slugs(), help="Build one privacy policy only.")
    parser.add_argument("--assets-dir", type=Path,
                        help="App assets/legal directory that receives the fallbacks.")
    parser.add_argument("--check", action="store_true",
                        help="Report files that differ from content/ and write nothing.")
    args = parser.parse_args()
    if args.assets_dir and not args.app:
        parser.error("--assets-dir requires --app")

    differing = []
    for path, text, document in outputs([args.app] if args.app else app_slugs(), not args.app):
        if args.check:
            current = path.read_text(encoding="utf-8") if path.is_file() else None
            same = current is not None and (
                json.loads(current) == document if document else current == text
            )
            if not same:
                differing.append(path.relative_to(LEGAL).as_posix())
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")

    if args.check:
        print("\n".join(differing) if differing else "all generated files match content/")
        sys.exit(1 if differing else 0)

    if args.assets_dir:
        args.assets_dir.mkdir(parents=True, exist_ok=True)
        for language in LANGUAGES:
            for source in (LEGAL / f"impressum{suffix(language)}.json",
                           LEGAL / args.app / f"datenschutz{suffix(language)}.json"):
                if source.is_file():
                    shutil.copy2(source, args.assets_dir / source.name)


if __name__ == "__main__":
    main()
