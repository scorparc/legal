"""One command to check that the legal texts are in order.

    py tools/check_legal.py              # generator, live URLs, app fallbacks, websites
    py tools/check_legal.py --offline    # skip the URL check

1. Generated files match content/ (build_legal.py --check).
2. Every published file is reachable on the public domain, JSON also via
   raw.githubusercontent.com (released apps load it from there), and the old
   github.io addresses still redirect.
3. The fallback texts bundled in the app repositories next to this one match
   the central texts.
4. The imprint and privacy pages in the website repositories match
   content/sites/ (sync_sites.py --check).

Exit code 0 = everything fine. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LEGAL = Path(__file__).resolve().parents[1]
PROJECTS = LEGAL.parent

PUBLIC = "https://legal.vardholt.com/"
OLD_PUBLIC = "https://scorparc.github.io/legal/"
RAW = "https://raw.githubusercontent.com/scorparc/legal/main/"

# slug -> fallback directory, relative to the folder that contains this repo.
FALLBACKS = {
    "babylog": "babylog/assets/legal",
    "baupilot": "BauPilot/assets/legal",
    "bonsafe": "BonSafe/assets/legal",
    "concretecalc": "ConcreteCalc/app/src/main/assets/legal",
    "familybash": "FamilyBash/assets/legal",
    "kidcento": "PocketMoney/app/src/main/assets/legal",
    "nametrends": "NameTrends/assets/legal",
    "papersnap": "PaperSnap/app/src/main/assets/legal",
    "plakettenalarm": "PlakettenAlarm/assets/legal",
    "scootkeeper": "ScootKeeper/assets/legal",
    "scootrules": "ScootRules/app/assets/legal",
    "sleeplog": "SleepLog/assets/legal",
    "switchrush": "SwitchRush/app/src/main/assets/legal",
    "zahntagebuch": "ZahnTagebuch/assets/legal",
}


def check_generator() -> list[str]:
    result = subprocess.run(
        [sys.executable, str(LEGAL / "tools" / "build_legal.py"), "--check"],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        return []
    output = (result.stdout + result.stderr).strip().splitlines()
    return [f"differs from content/: {line}" for line in output]


def check_sites() -> list[str]:
    result = subprocess.run(
        [sys.executable, str(LEGAL / "tools" / "sync_sites.py"), "--check"],
        capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"},
    )
    if result.returncode == 0:
        return []
    return (result.stdout + result.stderr).strip().splitlines()


def published_files() -> list[str]:
    tracked = subprocess.run(
        ["git", "ls-files", "-z"], cwd=LEGAL, capture_output=True, check=True,
    ).stdout.decode("utf-8").split("\0")
    return [
        name for name in tracked
        if name.endswith((".html", ".json"))
        and not name.startswith(("content/", "tools/"))
    ]


def fetch_problem(url: str, attempts: int = 3) -> str | None:
    for attempt in range(1, attempts):
        if fetch_once(url) is None:
            return None
        time.sleep(2 * attempt)
    return fetch_once(url)


def fetch_once(url: str) -> str | None:
    request = urllib.request.Request(url, headers={"User-Agent": "legal-check"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            if response.status != 200:
                return f"HTTP {response.status}: {url}"
    except urllib.error.HTTPError as error:
        return f"HTTP {error.code}: {url}"
    except OSError as error:
        return f"unreachable ({error}): {url}"
    return None


def check_urls() -> list[str]:
    urls = []
    for name in published_files():
        urls.append(PUBLIC + name)
        if name.endswith(".json"):
            urls.append(RAW + name)
        elif name.endswith(("datenschutz.html", "privacy.html")) or name == "impressum.html":
            urls.append(OLD_PUBLIC + name)
    with ThreadPoolExecutor(max_workers=8) as pool:
        return [problem for problem in pool.map(fetch_problem, urls) if problem]


def stale_online(name: str) -> str | None:
    """Reports a published JSON file whose online content differs from the local one."""
    request = urllib.request.Request(
        f"{PUBLIC}{name}?check={int(time.time())}", headers={"User-Agent": "legal-check"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            online = json.loads(response.read().decode("utf-8-sig"))
    except (OSError, ValueError) as error:
        return f"cannot read ({error}): {name}"
    return None if online == load(LEGAL / name) else f"online differs from local: {name}"


def check_online_current() -> list[str]:
    names = [name for name in published_files() if name.endswith(".json")]
    with ThreadPoolExecutor(max_workers=8) as pool:
        return [problem for problem in pool.map(stale_online, names) if problem]


def central_file(slug: str, name: str) -> Path | None:
    """Central counterpart of a bundled file, or None if it is not a legal text."""
    if slug == "kidcento":
        kind, _, language = Path(name).stem.partition("_")
        if kind in ("imprint", "privacy") and language:
            return LEGAL / "kidcento" / language / f"{kind}.json"
        return None
    if name.startswith("impressum"):
        return LEGAL / name
    if name.startswith("datenschutz"):
        return LEGAL / slug / name
    return None


def load(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check_fallbacks() -> list[str]:
    problems = []
    for slug, relative in FALLBACKS.items():
        directory = PROJECTS / relative
        if not directory.is_dir():
            problems.append(f"{slug}: folder not found: {relative}")
            continue
        stale = []
        for bundled in sorted(directory.glob("*.json")):
            central = central_file(slug, bundled.name)
            if central is None:
                continue
            if not central.is_file() or load(bundled) != load(central):
                stale.append(bundled.name)
        if stale:
            problems.append(f"{slug}: outdated in {relative}: {', '.join(stale)}")
    return problems


def report(title: str, problems: list[str]) -> bool:
    print(f"{'OK  ' if not problems else 'FAIL'} {title}")
    for problem in problems:
        print(f"     {problem}")
    return not problems


def main() -> None:
    parser = argparse.ArgumentParser(description="Check the central legal texts.")
    parser.add_argument("--offline", action="store_true", help="Skip the URL check.")
    args = parser.parse_args()

    results = [report("generated files match content/", check_generator())]
    if not args.offline:
        results.append(report("published URLs reachable", check_urls()))
        results.append(report("website shows the current texts", check_online_current()))
    results.append(report("app fallbacks up to date", check_fallbacks()))
    results.append(report("website texts match content/sites/", check_sites()))
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
