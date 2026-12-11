"""Write the imprint and website privacy texts into the website repositories.

Sources (edit these, never the files in the website repositories):
    content/imprint.json        provider, contact, VAT note, responsible person, dispute resolution
    content/sites/<folder>/     one template per generated page: website privacy text and
                                website-specific imprint additions

Templates take the common imprint parts as {{placeholders}}.

Usage:
    py tools/sync_sites.py                  # write all websites
    py tools/sync_sites.py --check          # report differences, write nothing
    py tools/sync_sites.py --site seedli    # one website only

The website repositories are expected next to this one. Standard library only.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

LEGAL = Path(__file__).resolve().parents[1]
PROJECTS = LEGAL.parent
TEMPLATES = LEGAL / "content" / "sites"
PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
SECTIONS = ("provider", "contact", "vat", "responsible", "dispute", "disclaimer")


def pages(folder: str, directory: str, *names: tuple[str, str, str]) -> list[tuple[str, str, str]]:
    """(template, target, language) for templates in content/sites/<folder>."""
    return [(f"{folder}/{template}", f"{directory}/{target}", language)
            for template, target, language in names]


def standard(folder: str, directory: str) -> list[tuple[str, str, str]]:
    return pages(folder, directory,
                 ("imprint.html", "impressum.html", "de"),
                 ("privacy.html", "datenschutz.html", "de"))


# site -> generated pages, paths relative to the folder that contains this repo.
SITES = {
    "vardholt-web": pages(
        "vardholt-web", "vardholt-web/src/content/legal",
        ("imprint-de.html", "legal-de.html", "de"),
        ("imprint-en.html", "legal-en.html", "en"),
        ("privacy-de.html", "privacy-de.html", "de"),
        ("privacy-en.html", "privacy-en.html", "en"),
    ),
    "baupilot": pages(
        "baupilot", "BauPilot/website/src/pages",
        ("privacy-de.astro", "de/datenschutz.astro", "de"),
        ("privacy-en.astro", "en/privacy.astro", "en"),
        ("imprint-en.astro", "en/legal-notice.astro", "en"),
    ),
    "entlastungsradar": standard("entlastungsradar", "Entlastungsradar/content-new/pages"),
    "seedli": standard("seedli", "Seedli/artikel/rechtliches"),
    "ibiza-expats": standard("ibiza-expats", "Ibiza Expats/content/legal"),
    "gruenderkonten": standard("gruenderkonten", "Gründerkonten/content/pages"),
    "geruestbau-boeblingen": standard("geruestbau", "Gerüstbau_Lead/sites/boeblingen/pages"),
    "geruestbau-reutlingen": standard("geruestbau", "Gerüstbau_Lead/sites/reutlingen/pages"),
    "neumann-werk": standard("neumann-werk", "Neumann-Werk/web/src/content"),
}

# Central JSON files that a website build imports directly.
COPIES = {
    "baupilot": [
        (name, f"BauPilot/assets/legal/{name}")
        for name in ("impressum.json", *(f"impressum_{lang}.json"
                                          for lang in ("en", "es", "fr", "it", "pt")))
    ],
}


def values(language: str) -> dict[str, str]:
    """Placeholder values from the central imprint, escaped for HTML."""
    imprint = json.loads((LEGAL / "content" / "imprint.json").read_text(encoding="utf-8"))
    sections = imprint[language]["sections"]
    if len(sections) != len(SECTIONS):
        raise SystemExit("content/imprint.json: section list changed, update SECTIONS")
    part = {key: section for key, section in zip(SECTIONS, sections)}
    lines = [html.escape(line, quote=False) for line in part["provider"]["body"].split("\n")]
    name, street, city, country = lines
    email = part["contact"]["body"].split(": ", 1)[1]
    link = f'<a href="mailto:{email}">{email}</a>'
    result = {
        "name": name,
        "street": street,
        "city": city,
        "country": country,
        "address": "<br>".join(lines),
        "email": email,
        "email_link": link,
        "contact": part["contact"]["body"].replace(email, link),
    }
    for key, section in part.items():
        result[f"h_{key}"] = html.escape(section["heading"], quote=False)
    for key in ("vat", "responsible", "dispute"):
        result[key] = html.escape(part[key]["body"], quote=False)
    return result


def render(template: str, language: str) -> str:
    text = (TEMPLATES / template).read_text(encoding="utf-8")
    known = values(language)

    def replace(match: re.Match[str]) -> str:
        if match[1] not in known:
            raise SystemExit(f"{template}: unknown placeholder {match[0]}")
        return known[match[1]]

    text = PLACEHOLDER.sub(replace, text)
    note = (f"Generated from the legal repo (content/sites/{template}) "
            "by tools/sync_sites.py. Do not edit here.")
    if template.endswith(".astro"):
        return text.replace("---\n", f"---\n// {note}\n", 1)
    return f"<!-- {note} -->\n{text}"


def outputs(site: str):
    """Yields (target relative to PROJECTS, text) for every generated file of a site."""
    for template, target, language in SITES[site]:
        yield target, render(template, language)
    for source, target in COPIES.get(site, []):
        yield target, (LEGAL / source).read_text(encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync legal texts into the website repos.")
    parser.add_argument("--site", choices=sorted(SITES), help="One website only.")
    parser.add_argument("--check", action="store_true",
                        help="Report files that differ and write nothing.")
    args = parser.parse_args()

    differing = []
    for site in [args.site] if args.site else SITES:
        for target, text in outputs(site):
            path = PROJECTS / target
            if not path.parent.is_dir():
                differing.append(f"{site}: folder not found: {Path(target).parent.as_posix()}")
                continue
            # Text mode ignores CRLF/LF differences from Git checkouts.
            if path.is_file() and path.read_text(encoding="utf-8") == text:
                continue
            differing.append(f"{site}: {target}")
            if not args.check:
                path.write_text(text, encoding="utf-8", newline="\n")

    if args.check:
        print("\n".join(differing) if differing else "all website texts match content/sites/")
        sys.exit(1 if differing else 0)
    print("\n".join(f"written {line}" for line in differing) if differing else "nothing to do")
    sys.exit(1 if any("folder not found" in line for line in differing) else 0)


if __name__ == "__main__":
    main()
