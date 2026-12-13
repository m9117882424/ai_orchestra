"""Check the RU/EN index, local Markdown links and manifest-backed examples."""

import argparse
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from demo.check import DATA, MANIFEST_SHA256, read_verified

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]\n]*\]\(\s*<?([^)\s>]+)>?(?:\s+[^)\n]*)?\s*\)")
REF = re.compile(r"^\s*\[[^]]+\]:\s*<?([^\s>]+)", re.M)
FENCE = re.compile(r"^```.*?^```[ \t]*$", re.M | re.S)
HEAD = re.compile(r"^#{1,6}\s+(.+?)\s*$", re.M)
INDEXES = ("docs/INDEX.ru.md", "docs/INDEX.en.md")
SHARED = {"policy/AGENTS.md", "demo/reports/ready.md", "demo/reports/blocked.md"}


def links(text):
    plain = FENCE.sub("", text)
    return LINK.findall(plain) + REF.findall(plain)


def anchors(text):
    names = set()
    for title in HEAD.findall(FENCE.sub("", text)):
        slug = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
        candidate = slug
        n = 0
        while candidate in names:
            n += 1
            candidate = f"{slug}-{n}"
        names.add(candidate)
    return names


def resolve(root, path, href):
    url = urlsplit(href)
    if url.scheme or url.netloc:
        return None
    target = (path.parent / unquote(url.path)).resolve() if url.path else path
    if not target.is_relative_to(root) or not target.exists():
        raise ValueError(f"{path.name}: broken local link {href}")
    if url.fragment and target.suffix == ".md":
        if unquote(url.fragment) not in anchors(target.read_text(encoding="utf-8")):
            raise ValueError(f"{path.name}: missing heading {href}")
    return target.relative_to(root).as_posix()


def check_links(root, docs):
    targets = {}
    for filename, text in docs.items():
        targets[filename] = {resolve(root, root / filename, href) for href in links(text)}
    return targets


def check_pairs(docs, targets):
    indexes = []
    for name in INDEXES:
        pairs = []
        for line in docs[name].splitlines():
            if line.startswith("| ["):
                row = links(line)
                if len(row) != 2:
                    raise ValueError(f"{name}: incomplete RU/EN row")
                pairs.append(tuple(row))
        indexes.append(pairs)
    if not indexes[0] or indexes[0] != indexes[1]:
        raise ValueError("RU and EN indexes disagree")
    covered = set(SHARED)
    for ru, en in indexes[0]:
        def index_path(href):
            return (ROOT / "docs" / href).resolve().relative_to(ROOT).as_posix()
        ru, en = map(index_path, (ru, en))
        if ru == en or covered.intersection((ru, en)):
            raise ValueError(f"Duplicate or invalid pair {ru} {en}")
        if en not in targets.get(ru, set()) or ru not in targets.get(en, set()):
            raise ValueError(f"Missing language switch {ru} <-> {en}")
        covered.update((ru, en))
    archive = {p for p, s in docs.items() if "> **Архив / Archive**" in s[:500]}
    for index in INDEXES:
        if not (archive | SHARED).issubset(targets[index]):
            raise ValueError(f"{index}: missing shared file or archive")
    if set(docs) != covered | archive:
        raise ValueError(f"Missing documentation pair: {set(docs) ^ (covered | archive)}")
    return len(indexes[0]), len(archive)


def example_sections():
    version = read_verified(DATA / "manifest.json", MANIFEST_SHA256)
    for lang in ("ru", "en"):
        blocks = []
        for item in version["examples"]:
            command = "python3 -I demo/check.py " + item["sha"]
            code = "код выхода" if lang == "ru" else "exit code"
            name = item["report"]
            blocks.append(f"```sh\n{command}\n```\n\n"
                          f"[{item['status']}](../../demo/reports/{name}.md) "
                          f"· {code} `{item['exit_code']}`")
        yield f"docs/pilot/quickstart.{lang}.md", "examples", "\n\n".join(blocks)
        commands = [" ".join(["python3", "-m", "pilot", *args]) for args in version["team_examples"]]
        yield f"docs/pilot/team.{lang}.md", "routes", "```sh\n" + "\n".join(commands) + "\n```"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-examples", action="store_true")
    args = parser.parse_args()
    for name, kind, body in example_sections():
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        start, end = f"<!-- {kind} -->", f"<!-- /{kind} -->"
        expected = start + "\n" + body + "\n" + end
        if args.write_examples and text.count(start) == 1 and text.count(end) == 1:
            text = text[:text.index(start)] + expected + text[text.index(end) + len(end):]
            path.write_text(text, encoding="utf-8")
        if expected not in text or text.count(start) != 1 or text.count(end) != 1:
            raise ValueError(f"{name}: stale examples, use --write-examples")
    files = list(ROOT.glob("*.md"))
    for directory in ("docs", "deploy", "policy", "demo", "pilot"):
        files.extend((ROOT / directory).rglob("*.md"))
    docs = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for p in files}
    targets = check_links(ROOT, docs)
    pairs, archive = check_pairs(docs, targets)
    print(f"OK · {pairs} RU/EN pairs · {archive} archive records · {len(docs)} Markdown files")


if __name__ == "__main__":
    main()
