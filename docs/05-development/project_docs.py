"""Handbook assertions extracted from project sources."""
from freshness import read, require

RULES = {'api': ('control_plane/app/main.py',
         ['@app.get("/health")', '@app.get("/api/summary")'],
         'Контрольная панель предоставляет `GET /health` и `GET /api/summary`. Демонстрационная '
         'проверка выполняется отдельно.',
         ['demo/check.py', 'control_plane/app/schemas.py']),
 'guides': ('demo/check.py',
            ['READY = "READY FOR HUMAN REVIEW"', 'BLOCKED = "BLOCKED"', 'parser.add_argument("sha"'],
            'Укажите полный SHA примера. Результат `READY FOR HUMAN REVIEW` передайте на ревью. При '
            '`BLOCKED` проверьте причину отказа.',
            ['docs/pilot/quickstart.ru.md']),
 'ops': ('demo/check.py',
         ['read_verified(data / "manifest.json", MANIFEST_SHA256)', '0 if ready else 1'],
         'В демонстрации проверяется контрольная сумма `manifest.json`. Код 0 означает готовность к '
         'ревью, код 1 — блокировку кандидата.',
         ['docs/G1_BACKUP_DR_RUNBOOK.ru.md', 'docs/G1_SCHEMA_MIGRATION_RUNBOOK.md'])}


WATCH = {area: [item[0], *item[3]] for area, item in RULES.items()}


def facts():
    blocks = {}
    for area, (path, fragments, paragraph, _) in RULES.items():
        source = read(path)
        for fragment in fragments:
            require(fragment in source, f"{area}: {path} no longer matches {fragment!r}")
        blocks[area] = paragraph
    return blocks
