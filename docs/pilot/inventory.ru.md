# Инвентаризация · 13 декабря 2026

**Русский** · [English](inventory.en.md) · [Реестр](../INDEX.ru.md)

Снимок публичного GitHub до изменений пилота. В таблице статус `ci/woodpecker` на вершине каждой ветки. Результат относится только к указанному SHA. Содержимое журналов на сервере CI отдельно не проверялось.

| Ветка или PR | Коммит | Woodpecker | База |
| --- | --- | --- | --- |
| main | [`82a57b11fb01fc05cd7b7b3755065e36e6d0ea79`](https://github.com/m9117882424/ai_orchestra/commit/82a57b11fb01fc05cd7b7b3755065e36e6d0ea79) | [success](https://ai.equippulse.com/ci/woodpecker/runs/1.html) | — |
| [#4](https://github.com/m9117882424/ai_orchestra/pull/4) | [`c5cb6a8e37b9e2e83a88b763dcc1e3046594a6c6`](https://github.com/m9117882424/ai_orchestra/commit/c5cb6a8e37b9e2e83a88b763dcc1e3046594a6c6) | [failure](https://ai.equippulse.com/ci/woodpecker/runs/2.html) | main |
| [#46](https://github.com/m9117882424/ai_orchestra/pull/46) | [`1a58dc433a8f0ea9ddd0ea104cf4fb6199288025`](https://github.com/m9117882424/ai_orchestra/commit/1a58dc433a8f0ea9ddd0ea104cf4fb6199288025) | [failure](https://ai.equippulse.com/ci/woodpecker/runs/3.html) | main |
| [#57](https://github.com/m9117882424/ai_orchestra/pull/57) | [`979c977f81311717fb90bc1be8bc7fc6b5f5ebe3`](https://github.com/m9117882424/ai_orchestra/commit/979c977f81311717fb90bc1be8bc7fc6b5f5ebe3) | [success](https://ai.equippulse.com/ci/woodpecker/runs/4.html) | main |
| [#58](https://github.com/m9117882424/ai_orchestra/pull/58) | [`e16588540e61e7cd255d6bb339e4bc5aad24114e`](https://github.com/m9117882424/ai_orchestra/commit/e16588540e61e7cd255d6bb339e4bc5aad24114e) | [success](https://ai.equippulse.com/ci/woodpecker/runs/5.html) | #57 |
| [#61](https://github.com/m9117882424/ai_orchestra/pull/61) | [`db843854e14d6b5f719dcd64c497cae66622a9ba`](https://github.com/m9117882424/ai_orchestra/commit/db843854e14d6b5f719dcd64c497cae66622a9ba) | [success](https://ai.equippulse.com/ci/woodpecker/runs/6.html) | #58 |

У #4 и #46 GitHub сообщил конфликты. Исправление кавычек #4 частично есть в main. В #46 нужно согласовать две ветви миграций. #57, #58 и #61 — зависимые черновики. Для #61 текущий результат отличается от старого сообщения об ошибке другого SHA. Изоляция, запуск на реальной сборке и проверка происхождения результатов требуют отдельной приёмки.

## Что можно воспроизвести

- В этом пакете работают [кабинет на localhost](workspace.ru.md), [локальная проверка](quickstart.ru.md) и [модель ролей](team.ru.md). Они не требуют подключения.
- На исходной базе операторский `scripts/codex_task.py` требует отдельных Git-каталога, CLI и входа. Его файлы сами по себе не создают запуск в кабинете.
- В исходном кабинете `POST /api/tasks/{task_id}/execute` выбирает `codex-subscription`. Без настроенного пути токена код возвращает 503 до постановки задачи. Явный `opencode` при выключенном разрешении даёт 403. Это отдельный лабораторный маршрут. Он не подключается демонстрацией.
- [#49](https://github.com/m9117882424/ai_orchestra/issues/49) открыта. В октябре документировались отрицательный и успешный прогоны трёх ролей на стенде. Ноябрьский снимок описывает другого кандидата. Свежего подтверждения рабочего кабинета на текущем SHA нет.
- [#56](https://github.com/m9117882424/ai_orchestra/issues/56) открыта. Полномочия разработчика, запись Git и цикл до релиза остаются вне пилота. В текущем коде единая авторизация менеджера. Выдача задач и отчётов не проверяет членство в компании. Запуск общего кабинета для клиентов заблокирован.

Woodpecker проверяет конфигурацию, зависимости, границы Compose и тесты. Сборка образов и испытания с Docker daemon выходят за пределы этой конфигурации. GitHub API показывает active для validate.yml на push и PR. Для этого пилота используется только Woodpecker на событии PR. Для исключения автоматического запуска GitHub Actions в коммите пилота нужна отметка `[skip actions]`. Статус новой ветки проверяйте отдельно по полному SHA.
