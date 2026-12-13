"""Offline, read-only release evidence example. No repository or model access."""

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

DATA = Path(__file__).resolve().parent / "v1"
MANIFEST_SHA256 = "9e91bd08d335cfc3d42b61663e4a36b057c6549777cb7e8151acaa6c597a491a"
SHA = re.compile("[a-f0-9]{40}")
READY = "READY FOR HUMAN REVIEW"
BLOCKED = "BLOCKED"


class Check(NamedTuple):
    name: str
    sha: str
    status: str
    digest: str
    summary: str = ""


def read_verified(path, expected):
    """Hash the very bytes that we parse. Never trust filenames from the CLI."""
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing or unsafe file / Файл отсутствует или небезопасен")
    with path.open("rb") as stream:
        raw = stream.read(8193)
    if len(raw) > 8192 or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("SHA-256 mismatch / Не совпадает SHA-256")
    return json.loads(raw.decode("utf-8"))


def verify(data, requested):
    rows = []
    blockers = []
    try:
        if data.is_symlink():
            raise ValueError("Unsafe dataset path / Небезопасный путь")
        manifest = read_verified(data / "manifest.json", MANIFEST_SHA256)
        required = manifest["required"]
        if manifest["version"] != 1 or not required:
            raise ValueError("Invalid policy / Неизвестные требования")
    except (OSError, ValueError, KeyError, TypeError):
        return [], ["Cannot verify the required checks in manifest.json. "
                    "/ Нельзя подтвердить список обязательных проверок в manifest.json."]

    for name, digest in required.items():
        try:
            proof = read_verified(data / f"{name}.json", digest)
            actual = proof["sha"]
            if proof["check"] != name or not SHA.fullmatch(actual):
                raise ValueError("Invalid check or SHA / Ошибка идентификатора проверки или SHA")
            summary = proof["summary"]
            if proof["result"] != "PASS":
                raise ValueError("No explicit PASS / Нет подтверждения PASS")
        except (OSError, KeyError, TypeError):
            blockers.append(f"{name} — Unreadable evidence / Нельзя прочитать доказательство")
            rows.append(Check(name, "UNKNOWN", "UNVERIFIED", digest))
        except ValueError as error:
            blockers.append(f"{name} — {error}")
            rows.append(Check(name, "UNKNOWN", "UNVERIFIED", digest))
        else:
            status = "PASS" if actual == requested else "PASS · SHA MISMATCH"
            rows.append(Check(name, actual, status, digest, summary))
            if actual != requested:
                blockers.append(f"{name} — PASS belongs to a different commit. "
                                "/ PASS получен для другого коммита.")
    return rows, blockers


def report(requested, data=DATA, checked_at=None):
    if not SHA.fullmatch(requested):
        raise ValueError("Expected a full SHA / Нужен полный SHA")
    rows, blockers = verify(data, requested)
    ready = bool(rows) and not blockers
    when = checked_at or datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    lines = [
        f"# {READY if ready else BLOCKED}", "",
        "AI Orchestra · Synthetic demo v1 / Синтетический пример v1", "",
        f"- Requested SHA / Запрошенный SHA `{requested}`",
        f"- Verified at / Время сверки (UTC) `{when}`",
        f"- Matching checks / Совпало проверок **{sum(row.status == 'PASS' for row in rows)}"
        f"/{len(rows) or '?'}**", "",
    ]
    if blockers:
        lines.extend(["## Why blocked / Причины блокировки", ""])
        lines.extend(f"- {reason}" for reason in blockers)
        lines.extend(["", "Obtain verifiable evidence for the requested SHA and check again. "
                      "/ Получите проверяемые доказательства для запрошенного SHA и повторите сверку.", ""])
    else:
        lines.extend(["All required checks match. A human decides whether to proceed. "
                      "/ Все обязательные проверки совпали. Решение о выпуске принимает человек.", ""])
    for name, actual, status, digest, summary in rows:
        lines.extend([
            f"## {name} · {status}", "",
            *([f"- {summary}"] if summary else []),
            f"- Tested SHA / Проверенный SHA `{actual}`",
            f"- Evidence / Файл `demo/v1/{name}.json`",
            f"- {'Expected / Ожидаемый' if actual == 'UNKNOWN' else 'Verified / Сверенный'} "
            f"SHA-256 `{digest}`", "",
        ])
    lines.extend(["---", ""])
    lines.append("Offline evidence only. No merge or release. "
                 "/ Сверены только локальные данные. Слияние и выпуск не выполнялись.")
    return "\n".join(lines) + "\n", 0 if ready else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha", help="Full synthetic commit SHA / Полный SHA из примера")
    requested = parser.parse_args().sha.lower()
    if not SHA.fullmatch(requested):
        parser.error("Expected 40 hex characters / Укажите 40 шестнадцатеричных знаков")
    output, code = report(requested)
    sys.stdout.buffer.write(output.encode("utf-8"))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
