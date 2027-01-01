"""TSM handbook checks. Run from the project root. Python 3.10+, no services."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path("docs/05-development")
LOCK = HERE / "freshness.lock.json"
PAGES = {"api": "03-api", "guides": "06-user-guides", "ops": "04-operations"}
START = "<!-- tsm:facts:start -->"
END = "<!-- tsm:facts:end -->"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    path = Path(path)
    require(path.resolve() == Path.cwd() / path and path.is_file(), f"{path}: missing or symlink")
    return path.read_text(encoding="utf-8")


def section(area):
    return Path("docs") / PAGES[area] / "README.md"


def snapshot(area, patterns):
    paths = {section(area)}
    for pattern in patterns:
        matches = {p for p in Path(".").glob(pattern)
                   if p.is_file() and not p.name.startswith("test_") and "tests" not in p.parts}
        require(matches or "*" in pattern, f"{area}: missing {pattern}")
        paths.update(matches)
    require(len(paths) > 1, f"{area}: empty watch list")
    return {p.as_posix(): hashlib.sha256(read(p).encode()).hexdigest() for p in sorted(paths)}


def check(render=False, review=None, note=None):
    import project_docs as project

    require(set(project.WATCH) == set(PAGES), "Expected api, guides and ops profiles")
    facts = project.facts()
    require(set(facts) == set(PAGES), "Incomplete documentation coverage")
    for area in PAGES:
        path = section(area)
        text = read(path)
        require(text.count(START) == text.count(END) == 1 and text.index(START) < text.index(END),
                f"{path}: invalid tsm:facts boundaries")
        require(facts[area].strip(), f"{area}: empty facts")
        before, tail = text.split(START)
        old, after = tail.split(END)
        expected = "\n" + facts[area].strip() + "\n"
        if old != expected:
            if not render:
                first = next((i for i, (a, b) in enumerate(zip(old.splitlines(), expected.splitlines()))
                              if a != b), min(len(old.splitlines()), len(expected.splitlines())))
                raise ValueError(f"{area}: {path}:{before.count(chr(10))+1+first}: "
                                 "implementation differs, inspect --render diff")
            path.write_text(before + START + expected + END + after, encoding="utf-8")
            print("updated", path)
    if render:
        print("Review records unchanged")
        return 0

    require(not LOCK.is_symlink(), "Invalid review file")
    records = json.loads(read(LOCK)) if LOCK.exists() else {}
    require(isinstance(records, dict) and set(records) <= set(PAGES), "Invalid review areas")
    pending = []
    for area, patterns in project.WATCH.items():
        current = snapshot(area, patterns)
        entry = records.get(area, {})
        require(isinstance(entry, dict) and isinstance(entry.get("files", {}), dict),
                f"{area}: invalid review")
        previous = entry.get("files", {})
        changed = sorted(k for k in previous.keys() | current.keys()
                         if previous.get(k) != current.get(k))
        reason = entry.get("reason")
        if review == area:
            require(changed, f"{area}: no change to review")
            require(note and len(note.split()) >= 5 and note.strip() != reason,
                    f"{area}: give a new, specific review reason")
            records[area] = {"files": current, "reason": note.strip()}
        elif changed or not isinstance(reason, str) or len(reason.split()) < 5:
            pending.append(area)
            print(f"{area}: review {section(area)} and related texts. Changed: "
                  + ", ".join(changed or ["missing review reason"]))
    if review:
        LOCK.write_text(json.dumps(records, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                        encoding="utf-8")
        print("Recorded", review, "review only. Run checks again.")
        return 0
    if pending:
        return 1
    print("OK: api, guides, ops")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--render", action="store_true", help="Update only generated sections")
    mode.add_argument("--review", choices=PAGES, help="Record a completed review of one area")
    parser.add_argument("--note", help="What was checked and why the instructions are correct")
    args = parser.parse_args()
    if bool(args.review) != bool(args.note):
        parser.error("Use --review AREA and --note together")
    sys.path.insert(0, str(Path.cwd()))
    try:
        sys.exit(check(args.render, args.review, args.note))
    except (ValueError, OSError, SyntaxError, KeyError, ImportError) as exc:
        sys.exit(f"Documentation: {exc}")
