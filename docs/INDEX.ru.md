# Реестр документации

**Русский** · [English](INDEX.en.md)

Для локального запуска нужны только материалы первого раздела. Изменяйте обе версии одной парой в том же PR. Полные исходные технические документы сохранены. Версии со специальной пометкой содержат сокращённое изложение.

## Пилот

| RU | EN |
| --- | --- |
| [AI Orchestra · Проверка готовности релиза](../README.md) | [AI Orchestra · Release readiness](../README.en.md) |
| [Реестр документации](INDEX.ru.md) | [Documentation index](INDEX.en.md) |
| [Первый отчёт за пять минут](pilot/quickstart.ru.md) | [Your first report in five minutes](pilot/quickstart.en.md) |
| [Локальный кабинет компании](pilot/workspace.ru.md) | [Local company workspace](pilot/workspace.en.md) |
| [Диалоги по заданиям и Telegram](pilot/telegram.ru.md) | [Task conversations and Telegram](pilot/telegram.en.md) |
| [Разбор задания с исполнителем](pilot/executor.ru.md) | [Interactive task analysis](pilot/executor.en.md) |
| [Компания, роли и подключения](pilot/team.ru.md) | [Company roles and connections](pilot/team.en.md) |
| [Устройство и эксплуатация локальной проверки](pilot/guide.ru.md) | [Local verifier architecture and operations](pilot/guide.en.md) |
| [Инвентаризация · 13 декабря 2026](pilot/inventory.ru.md) | [Inventory · 13 December 2026](pilot/inventory.en.md) |
| [Дорожная карта пилота и порядок выпуска](pilot/acceptance.ru.md) | [Pilot roadmap and release procedure](pilot/acceptance.en.md) |

## Справочник платформы

| RU | EN |
| --- | --- |
| [AI Orchestra — виртуальный отдел разработки и аналитики](PLATFORM.md) | [Operator platform](PLATFORM.en.md) |
| [AI Orchestra v1 — архитектурные границы](ARCHITECTURE_V1.md) | [Architecture and trust boundaries](ARCHITECTURE_V1.en.md) |
| [Подписочный оркестр: микроспринты](CODEX_MICRO_SPRINTS.md) | [Operator microtasks](CODEX_MICRO_SPRINTS.en.md) |
| [G2.1 Repository Registry](G2_REPOSITORY_REGISTRY.md) | [G2.1 · Repository registry](G2_REPOSITORY_REGISTRY.en.md) |
| [G2.2 Trusted Repo Manager](G2_TRUSTED_REPO_MANAGER.md) | [G2.2 · Trusted repository manager](G2_TRUSTED_REPO_MANAGER.en.md) |
| [G2.3 Durable Task Workspaces](G2_TASK_WORKSPACES.md) | [G2.3 · Durable task workspaces](G2_TASK_WORKSPACES.en.md) |
| [G3.1 — Disposable Runner Boundary](G3_DISPOSABLE_RUNNER_BOUNDARY.md) | [G3.1 · Disposable runner](G3_DISPOSABLE_RUNNER_BOUNDARY.en.md) |
| [G3.2 — Durable Runner Jobs](G3_DURABLE_RUNNER_JOBS.md) | [G3.2 · Durable runner jobs](G3_DURABLE_RUNNER_JOBS.en.md) |
| [G5 — Telegram-уведомления AI Orchestra](G5_TELEGRAM_NOTIFICATIONS.md) | [G5 · Optional Telegram notifications](G5_TELEGRAM_NOTIFICATIONS.en.md) |
| [Repo Manager: SSH deploy key (GitHub, read-only)](REPO_MANAGER_SSH_DEPLOY_KEY.md) | [Read-only repository SSH transport](REPO_MANAGER_SSH_DEPLOY_KEY.en.md) |
| [AI Orchestra — Execution Platform V2.1 Roadmap](ROADMAP_EXECUTION_PLATFORM_V2.md) | [Execution Platform V2.1 roadmap](ROADMAP_EXECUTION_PLATFORM_V2.en.md) |
| [AI Orchestra — High-Assurance Architecture](HIGH_ASSURANCE_ARCHITECTURE.md) | [High-assurance architecture policy](HIGH_ASSURANCE_ARCHITECTURE.en.md) |
| [Подписочный маршрут Codex](CODEX_SUBSCRIPTION_LANE.ru.md) | [Codex subscription lane — runbook](CODEX_SUBSCRIPTION_LANE.md) |
| [Профили требований к надёжности](DOMAIN_ASSURANCE_PROFILES.ru.md) | [AI Orchestra — Domain Assurance Profiles](DOMAIN_ASSURANCE_PROFILES.md) |
| [G1 · Резервное копирование и восстановление](G1_BACKUP_DR_RUNBOOK.ru.md) | [G1 Backup / Disaster Recovery Runbook](G1_BACKUP_DR_RUNBOOK.md) |
| [G1 · Жизненный цикл выполнения](G1_EXECUTION_LIFECYCLE.ru.md) | [G1 Durable Execution Lifecycle](G1_EXECUTION_LIFECYCLE.md) |
| [G1 · Воспроизводимые зависимости](G1_REPRODUCIBLE_DEPENDENCIES_PLAN.ru.md) | [G1 Reproducible Dependencies — implementation plan](G1_REPRODUCIBLE_DEPENDENCIES_PLAN.md) |
| [G1 · Выпуск и миграция схемы](G1_SCHEMA_MIGRATION_RUNBOOK.ru.md) | [Control Plane Schema Migration Runbook](G1_SCHEMA_MIGRATION_RUNBOOK.md) |
| [G1 · Изолированный эксперимент Temporal](G1_TEMPORAL_DURABILITY_POC.ru.md) | [G1 Temporal durable-workflow PoC](G1_TEMPORAL_DURABILITY_POC.md) |
| [G4 · Доказательства и наблюдаемость](G4_EVIDENCE_OBSERVABILITY.ru.md) | [G4 — Evidence, Result Package & Observability](G4_EVIDENCE_OBSERVABILITY.md) |
| [Целевая архитектура для критичных систем](SAFETY_CRITICAL_ARCHITECTURE_BASELINE_V1.ru.md) | [AI Orchestra — Safety-Critical Architecture Baseline v1](SAFETY_CRITICAL_ARCHITECTURE_BASELINE_V1.md) |
| [Организация работы с критичными системами](SAFETY_CRITICAL_DEPARTMENT_MODEL.ru.md) | [AI Orchestra — Safety-Critical Department Operating Model](SAFETY_CRITICAL_DEPARTMENT_MODEL.md) |
| [Изоляция контейнера Codex](../deploy/codex-worker/security/README.ru.md) | [Codex subscription container confinement (Issue #49)](../deploy/codex-worker/security/README.md) |

## Общие файлы

Общий источник примеров — [манифест](../demo/v1/manifest.json). Правила проекта — [AGENTS](../policy/AGENTS.md). Двуязычные отчёты генерируются из демонабора.

- [READY FOR HUMAN REVIEW](../demo/reports/ready.md)
- [BLOCKED](../demo/reports/blocked.md)

## Архив

Материалы относятся только к указанным датам и версиям.

- [G1 Production Acceptance Record — 2026-09-07](G1_PRODUCTION_ACCEPTANCE_2026-09-07.md)
- [G3 Production Acceptance — 2026-09-17](G3_PRODUCTION_ACCEPTANCE_2026-09-17.md)
- [AI Orchestra — High-Assurance Gap Audit](HIGH_ASSURANCE_AUDIT_2026-09-04.md)
- [AI Orchestra — Independent Design Review 2026-09-04](INDEPENDENT_DESIGN_REVIEW_2026-09-04.md)
- [Чекап G0–G3 перед G4 — 17.09.2026](PRE_G4_CHECKUP_2026-09-17.md)
- [Состояние AI Orchestra и версии](PROJECT_STATUS.md)


## Разделы документации

| RU | EN |
| --- | --- |
| [Обзор](README.md) | [Overview](README.en.md) |
| [Правила работы](01-business/README.md) | [Business rules](01-business/README.en.md) |
| [Архитектура и данные](02-architecture/README.md) | [Architecture and data](02-architecture/README.en.md) |
| [API и интеграции](03-api/README.md) | [Interfaces](03-api/README.en.md) |
| [Эксплуатация и восстановление](04-operations/README.md) | [Operations and recovery](04-operations/README.en.md) |
| [Разработка и тестирование](05-development/README.md) | [Development and tests](05-development/README.en.md) |
| [Руководства пользователей](06-user-guides/README.md) | [User guide](06-user-guides/README.en.md) |
| [Безопасность и лицензии](07-security/README.md) | [Security and licensing](07-security/README.en.md) |
| [Выпуски и состав поставки](08-releases/README.md) | [Release evidence](08-releases/README.en.md) |
| [Планы развития](09-roadmap/README.md) | [Roadmap](09-roadmap/README.en.md) |
| [Архив и протоколы проверок](10-archive/README.md) | [Audit history](10-archive/README.en.md) |
