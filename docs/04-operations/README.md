# Эксплуатация и восстановление · AI Orchestra · Проверка готовности

[Все разделы](../README.md) · [English](README.en.md)

При отказе найдите несовпадающий SHA в отчёте. Соберите доказательства заново для нужной ревизии, затем повторите сверку.

## Проверить по исходникам

- [demo/reports/blocked.md](../../demo/reports/blocked.md)

## Материалы

- [docs/G1_BACKUP_DR_RUNBOOK.md](../G1_BACKUP_DR_RUNBOOK.md)
- [docs/G1_BACKUP_DR_RUNBOOK.ru.md](../G1_BACKUP_DR_RUNBOOK.ru.md)
- [docs/G1_SCHEMA_MIGRATION_RUNBOOK.md](../G1_SCHEMA_MIGRATION_RUNBOOK.md)
- [docs/G1_SCHEMA_MIGRATION_RUNBOOK.ru.md](../G1_SCHEMA_MIGRATION_RUNBOOK.ru.md)
- [docs/REPO_MANAGER_SSH_DEPLOY_KEY.en.md](../REPO_MANAGER_SSH_DEPLOY_KEY.en.md)
- [docs/REPO_MANAGER_SSH_DEPLOY_KEY.md](../REPO_MANAGER_SSH_DEPLOY_KEY.md)

<!-- tsm:facts:start -->
В демонстрации проверяется контрольная сумма `manifest.json`. Код 0 означает готовность к ревью, код 1 — блокировку кандидата.
<!-- tsm:facts:end -->
