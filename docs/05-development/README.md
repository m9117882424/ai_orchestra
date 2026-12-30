# Разработка и тестирование · AI Orchestra · Проверка готовности

[Все разделы](../README.md) · [English](README.en.md)

Запустите python3 -m scripts.check_pilot_docs. Для каждой пары проверьте обратные ссылки и соответствие примеров манифесту.

### Проверка в Woodpecker

Для проверки документации запустите из корня чистой копии с Git, Bash и Python 3.10+ команду `woodpecker-cli exec --local --backend-engine local --pipeline-event manual docs/05-development/woodpecker.yml`. При обновлении исходников сверяйте также профильные тесты проекта. Проверка документов не обращается к сервисам.

[Валидатор](../05-development/check_docs.py) · [Конфигурация Woodpecker](../05-development/woodpecker.yml)

## Проверить по исходникам

- [scripts/check_pilot_docs.py](../../scripts/check_pilot_docs.py)

## Материалы

- [docs/CODEX_MICRO_SPRINTS.en.md](../CODEX_MICRO_SPRINTS.en.md)
- [docs/CODEX_MICRO_SPRINTS.md](../CODEX_MICRO_SPRINTS.md)
- [docs/CODEX_SUBSCRIPTION_LANE.md](../CODEX_SUBSCRIPTION_LANE.md)
- [docs/CODEX_SUBSCRIPTION_LANE.ru.md](../CODEX_SUBSCRIPTION_LANE.ru.md)
