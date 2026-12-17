# Второй аудит навыков: что попадает в задачу

База: чистая локальная ветка **codex/skill-audit-pilots**,
`eeb3bc78f4514c8cd83078370bf9fab76dc5c80e`. Её родитель и проверенный
публичный main: `d4deadd7b6f290dee520551a79d7d1f2d8b3e70f`. Работа ведётся
в **codex/skill-audit-round-two**. Это не новый релиз.

## Измерения

- В исходном HTML 416 строк. В Git 416 SKILL.md, в индексе 416 уникальных
  имён. В первом diff изменены 10 манифестов, один из них — ремонт YAML.
  Это не свидетельство десяти улучшений качества модели. Очередь 27 + 47
  включает пилоты; это не ещё 74 независимых эксперимента.
- Проверены YAML, имя, описание, канонический SHA-256, ссылки на локальные
  ресурсы и штатная инвентаризация всех 416. Не обнаружено битых локальных
  ссылок, дубликатов имён или одинаковых тел. Исходные 35 пинов проверены
  по байтам raw GitHub; добавлены ещё два с отдельной проверкой. Не проверялась
  доступность каждого внешнего URL за пределами выборки.
- 47 описаний используют общую фразу о specialist agent perspective.
  У cloud-infrastructure-agent и firebase-google-cloud-agent пересечение
  множеств слов / объединение = 0,881 (латиница, цифры и дефис, lowercase).
  Общий шаблон, разные границы облака: не объединять. Короткие
  forms-checkout-ux и programmatic-seo-pages содержат критерии проверок;
  длина сама по себе не доказывает дефект.

Оба варианта `scripts/skill_catalog.py:select_profile` загружены из разных
каталогов. Для каждой строки новый пустой проект, balanced, 4 навыка, 8000
символов. В [test_second_audit.py](../tests/test_second_audit.py) полный
набор: для парного замера исключены три дополнительных запроса
`SEO and PPC`, `Дубли событий PostHog`, `MCP Apps resourceUri`. Сумма
26 профилей: **61 → 30 включений; 89 020 → 50 039 символов тел**.
Это не токены, не замер контекста всего Codex и не A/B качества ответов.
Сохранённые в старом проекте навыки не удаляются. Тестируется нативный профиль,
а не все подсказки в выводе kernel. Расширенные режимы и явные пакеты
сохраняют дополнительные кандидаты.

| Вход | Первый → второй проход | Символы |
|---|---|---:|
| Ошибка CI при сборке PR | генерация CI → разбор сбоя | 432 → 1279 |
| Сгенерируй конфиг CI | только ci-cd-automation в обоих | 432 → 432 |
| Read Google Ads GAQL report | три → один reporting | 3244 → 1476 |
| Change Google Ads budget | три → проект изменений, без права записи | 2626 → 829 |
| SEO audit canonical hreflang | исключены Python packaging и Astro | 4202 → 419 |
| Проверь SEO и PPC | пропущенный PPC → два профильных навыка | 5832 → 1889 |
| PostHog duplicate events | карта кода → аналитик с воспроизведением | 877 → 2082 |
| PostHog flush shutdown SDK | MCP и карта → staff-debugger-agent | 4660 → 5558 |
| MCP server tool security review | builder + review → только review | 4916 → 3783 |
| MCP server tool implementation | builder и security review сохранены | 4916 → 4916 |
| 1С OData обмен заказами | четыре → проверка контракта | 7456 → 2330 |
| Bitrix24 crm.deal.list pagination | два → проверка контракта | 3797 → 2330 |
| Ozon Seller API orders pagination | четыре → проверка контракта | 6000 → 2330 |
| Telegram webhook redelivery | четыре → надёжность повторной доставки | 6550 → 1126 |
| AI SDK abort streaming | исключён несвязанный eval harness | 3592 → 1241 |

## Пять повторных пилотов

Входы и команды — [первый протокол](skill-pilots.md), фикстуры
[test_skill_pilots.py](../tests/test_skill_pilots.py). Сервисные операции не выполнялись.

| Задача | Рабочий / пограничный случай | Уровень |
|---|---|---|
| Playwright CLI | Save → Saved; вторая кнопка Locked осталась disabled. trace 15 551 байт, сессия закрыта | CLI 0.1.26 и Chrome на loopback |
| MCP Builder | quantity 7 принято; 8 при той же схеме, разный fallback, отказ доступа и отмена различены | Внутрипроцессный mock; не проверяет SDK или транспорт |
| PostgreSQL | 10 000 строк, одинаковые первые 5 ID, Seq Scan → Index Only Scan; с generic plan снова Seq Scan | PGlite 0.6.3, не замер latency |
| SEO | noindex, canonical и нет обратного hreflang; обратная ссылка подтверждается, недоступная страница даёт unknown | Штатные парсеры, подмена HTTP |
| Google Ads | клиент B, 7+7 дней с 29 февраля; неизвестный клиент и незакрытый период отклонены | Строки GAQL, не приёмка API |

## Десять кандидатов из очереди

Ссылки закреплены на конкретных файлах. Числа — символы локального тела
до изменений / полного текста внешнего файла с заголовком, без дополнительных
справочников. Сравнение инструкций на общем входе, не запуск чужого агента.
Лицензии — по файлу компонента при наличии, иначе по корню. Код не копировался.

### Программирование и PR/CI

| Локальный → кандидат | Общая задача и результат | Решение |
|---|---|---|
| ci-failure-triage → [gh-fix-ci](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/gh-fix-ci/SKILL.md) 1279/3651, Apache-2.0, gh + Python | Внешний check без Actions run: кандидат отделяет URL от логов. Локальный PR review уже содержит этот пин; triage различает merge и head | Не дублировать, исправлен выбор triage |
| pr-review-response-agent → [gh-address-comments](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/gh-address-comments/SKILL.md) 1552/1278, Apache-2.0, gh + Python | Устаревший thread и активный комментарий: у кандидата есть сборщик, у нас фильтр актуальности и запрет самовольного resolve | Оставить, уточнить триггер |
| pytest-fixtures-and-parametrization → [python-testing-patterns](https://github.com/wshobson/agents/blob/ec7a90c03fcb6a453bf79e14de611b23d04c1c53/plugins/python-development/skills/python-testing-patterns/SKILL.md) 2979/7282, MIT, pytest/mock | При retry после timeout у кандидата есть пример side effects. Для изоляции parametrized fixture локальные teardown и scope точнее | Не заменять; профиль 6249 → 2979 |

### AI/MCP и интеграции

| Локальный → кандидат | Общая задача и результат | Решение |
|---|---|---|
| mcp-apps-ui-workflow → [create-mcp-app](https://github.com/modelcontextprotocol/ext-apps/blob/ceb8dba531b4b381f9167b850ee30c221c806e8f/plugins/mcp-apps/skills/create-mcp-app/SKILL.md) 3321/7869, переход MIT/Apache-2.0, документация CC-BY-4.0, MCP Apps SDK | Устаревший URI панели: исходный текст требует метаданные, кандидат показывает точное поле. Локальный Python проверяет три представления без рендера | Дополнить, только ссылка; теперь 3882 |
| agents-sdk-production-workflow → [agents-sdk](https://github.com/openai/plugins/blob/b81fd9eb0c96f5cfa06cab4479560bdec4c52592/plugins/cloudflare/skills/agents-sdk/SKILL.md) 6692/5581, Apache-2.0, Workers + Durable Objects | Для WebSocket на Cloudflare кандидат конкретнее. Для клиентской отмены OpenAI это другая платформа | Не брать глобально |

### Веб и браузер

| Локальный → кандидат | Общая задача и результат | Решение |
|---|---|---|
| webapp-visual-regression → [webapp-testing](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/webapp-testing/SKILL.md) 432/3861, Apache-2.0, Python Playwright, браузер | Удобен запуск нескольких серверов. Контрпример в локальном Chrome: HTML с Ready и незакрытым fetch; кнопка видна, networkidle через 2 секунды даёт TimeoutError | Не заменять критерием сетевого покоя |

### SEO/GEO

| Локальный → кандидат | Общая задача и результат | Решение |
|---|---|---|
| ai-search-geo-audit → [ai-seo](https://github.com/coreyhaines31/marketingskills/blob/913b9028f33948979784d5fe012f604d42eb9b7c/skills/ai-seo/SKILL.md) 748/35153, MIT, references и выборка выдачи | Для конкурентного аудита больше разрезов, для ссылки, упоминания и таймаута важнее знаменатель: 1/2 наблюдений | Оставить; профиль 3099 → 748 |
| seo-structured-data-validation → [schema](https://github.com/coreyhaines31/marketingskills/blob/913b9028f33948979784d5fe012f604d42eb9b7c/skills/schema/SKILL.md) 745/6912, MIT, справочники и инструменты проверки | FAQ в JSON-LD без видимого текста: оба требуют сверки; синтаксис не гарантирует показ. Подробный выбор типа не нужен для одного дефекта | Оставить |

### Реклама и аналитика

| Локальный → кандидат | Общая задача и результат | Решение |
|---|---|---|
| conversion-tracking-gtm-ga4 → [conversion-tracking](https://github.com/coreyhaines31/marketingskills/blob/913b9028f33948979784d5fe012f604d42eb9b7c/skills/conversion-tracking/SKILL.md) 446/30926, MIT, references, отладчик GTM/GA4 для живой проверки | Тег сработал, приём не подтверждён: кандидат даёт больше платформенных примеров, оба требуют подтверждения получения | Оставить, нет контролируемого доступа к приёмнику |
| google-ads-mcp-reporting → [google-ads-api-mcp-setup](https://github.com/google/skills/blob/1314e65b4119ad08930ea759af5df8dfb25b13b8/skills/ads/google-ads-api-mcp-setup/SKILL.md) 1476/23531, Apache-2.0, GCP, OAuth, CLI | Настройка нового сервера у кандидата глубже, но чтение готового отчёта не требует выдачи новых прав | Не брать для отчёта |

## Что нашла сама

Пять первичных источников **вне списка замен**. Это технические контракты
и тесты авторов, не пять новых устанавливаемых навыков.

| Файл и зависимости | Сценарий, выигрыш, решение |
|---|---|
| [PostHog events](https://github.com/PostHog/posthog.com/blob/fc37b582c190ca1ae987b8651d94f7a1c0e41b03/contents/docs/data/events.mdx), MIT для contents, Markdown | Вместо общего совета про дубли: различать день UTC, UUID, имя события и идентификатор. В локальном replay 6 попыток → 5 потенциальных групп, 1 повтор. Данные не отправляются, результат не равен продажам |
| [PostHog shutdown tests](https://github.com/PostHog/posthog-js/blob/d83699316dd5a7bd27afaa93a654589e1ae74fd7/packages/browser/src/__tests__/posthog-core.shutdown.test.ts), Apache-2.0, JS test runner, browser SDK | Падение cleanup не должно поглотить flush. Подробнее общего lifecycle, но существующий debugger уже разбирает очереди и изоляцию; направить туда, не переносить весь browser suite на Node |
| [Vercel AI stream tests](https://github.com/vercel/ai/blob/1a4307aa46a2ac8161fa71c3d337525d6fa2d3c4/packages/ai/src/generate-text/stream-text.test.ts), Apache-2.0, TypeScript/Vitest | Отмена во время задержки повтора и передача signal в tool проверяются отдельно. Не подключать весь файл к каждому стриму: около 1,1 млн символов. Сохранить точечный клиентский маршрут |
| [Bitrix24 v2 fetch-list](https://github.com/bitrix24/b24jssdk/blob/67cf92c2762612cfe7eaf2c5362111bb13ee48a6/packages/jssdk/src/core/actions/v2/fetch-list.ts), MIT, TypeScript/B24 SDK | Отмена при удержании страницы и предел числа страниц полезнее одного offset. Не переносить SDK-специфичный фильтр на Ozon/1С; оставить общий replay |
| [grammY update](https://github.com/grammyjs/types/blob/e07aa4a99abf41cb24bd7e2cf6b532594bcf12c2/update.ts), MIT, TypeScript | Типы уточняют форму update, не доказывают устойчивость к повторной доставке. Сохранить составную идентичность по боту и update_id, исключить общий архитектурный сценарий |

## Диагноз Doctor

На базе: маркеры PowerShell на строках 335 и 337 штатного doctor. В обычном
HOME записан BEGIN old-sessions, но нет END за 40 с. Временные USERPROFILE и
CODEX_HOME: 28,88 с, 30 OK, 5 WARN, 0 FAIL. На обычной машине Documents/Codex
является junction на дерево проектов. Фильтр применялся уже после рекурсивного
обхода. Какой именно каталог тормозил, не установлено.

Теперь каталоги зависимостей отсекаются до спуска. Вложенные ссылки и reparse
points не обходятся; корневой junction допустим. Отдельный процесс ограничен
8 с, превышение маркируется WARN с именем шага. Незавершённый обход не означает
отсутствие проблем. Для расширенной проверки:
`pwsh -NoProfile -File scripts/srednoff-os-doctor.ps1 -ProjectPath . -OldSessionsTimeoutSeconds 60 -Json`.
Повтор после правок: обычный 17,10 с, 35 OK/1 WARN (неполный old-sessions);
чистый 15,59 с, 30 OK/5 WARN (нет конфигурации, hooks, MCP inventory,
автоматизации и полного статуса). Оба без FAIL. Эти времена с разными
диагностическими условиями не являются benchmark.

Вторая причина: v211 проверял CODEX_HOME, а инвентаризация брала HOME.
Теперь для чтения и записи приоритет у явных параметров, затем CODEX_HOME,
затем HOME/.codex. Секция env не может подменить поле command.
Тест использует только отдельные временные каталоги.

Финальный `pwsh -NoProfile -File scripts/srednoff-os-doctor.ps1 -ProjectPath . -RunEvals`
в обычном HOME: 98,7 с, код 0, 49 OK / 1 WARN / 0 FAIL. До отдельной
проверки полноты старых сессий WARN остаётся открытым. Скрипты PowerShell
проверялись отдельными процессами с именем шага и лимитом 180 с, Doctor
с evals — 480 с. Это лимиты испытания, не новые глобальные настройки.

При регрессии нашли ошибку в тестовом вводе (`TURBO:` не равен команде
`TURBO `) и ошибку Windows PowerShell при чтении русских выражений без
BOM. Первая исправлена в тесте с проверкой флага, вторая — в роутере
через Unicode escapes. Русский запрос проверен и в powershell, и в pwsh.

Контрольные микропримеры для оценки рекомендаций (не сетевые запросы):
из трёх review threads оставлен один актуальный незакрытый; mock после
TimeoutError вернул 7 на втором вызове; цена в разметке сопоставлена с
двумя текстами (одно совпадение и одно расхождение); для клиентских
попыток [1,1,2] и приёмника [1] только одно из двух событий подтверждено.
Это проверки ожидаемого результата, а не прогон сторонних пакетов.

## Что изменила и почему

Регрессии — [test_second_audit.py](../tests/test_second_audit.py) и
[test_skill_pilots.py](../tests/test_skill_pilots.py).
Для точечного отката каждой строки в чистой рабочей копии вернуть указанные файлы
из eeb3bc7, затем пересобрать производные файлы командами CI без флага --check.
Новые файлы при откате удалять только при совпадении с установленной версией.
Для всей ветки после интеграции использовать git revert коммита второго аудита.

| Файлы относительно корня | Проверка и единица отката |
|---|---|
| scripts/check_old_sessions.py, scripts/srednoff-os-doctor.ps1 | Diagnostics: обход и именованный таймаут. Откатывать вместе |
| scripts/srednoff-os-mcp-inventory.ps1 | Diagnostics: раздельные HOME и секции |
| scripts/update_installed_library.py, tests/test_compact_discovery.py | После установки обнаружены устаревшие пассивные копии трёх якорей. Обновлять обе копии независимо с проверкой конфликтов. Откат: вернуть updater, восстановить заменённые копии из резервной папки |
| .codex/skills/quality-cost-skill-kernel/scripts/select_core_capabilities.py, scripts/skill_catalog.py, scripts/srednoff-os-domain-router.ps1 | TargetedProfiles, PilotProfiles, штатные evals. Откатывать вместе |
| .codex/skills/ppc-budget-bid-optimizer/SKILL.md | TargetedProfiles: проект бюджета, не отчёт; ручная проверка ограничений |
| .codex/skills/analytics-engineer-agent/{SKILL.md,scripts/event_replay.py} | OfflineFixtures: граница суток, разные имена и пользователи |
| .codex/skills/mcp-apps-ui-workflow/{SKILL.md,scripts/check_binding.py} | OfflineFixtures: отсутствующий, устаревший и неоднозначный ресурс |
| registry/UPSTREAM_SKILLS_LOCK.json, scripts/skill_maintenance.py | upstream-lock, откатывать соответствующие записи вместе со ссылками |
| .codex/skill-index.json, .codex/srednoff-os/{maintenance-inventory.json,skill-quality-report.json} | index, inventory, audit --check; только генератор |
| README.md, README.ru.md, QUALITY.md, CHANGELOG.md, этот отчёт | validate-docs, git diff --check; возвращать с соответствующим изменением |

## Итог локальных проверок

| Команда или группа | PASS / FAIL / SKIP | Ограничения |
|---|---:|---|
| `python -m unittest discover -s tests -v` | 105 / 0 / 1 | Unix Bash bootstrap; повторный прогон 313,3 с после правки кодировки |
| `python -m unittest discover -s benchmarks -p "test_*.py" -v` | 25 / 0 / 2 | Linux descriptor-relative reads и отсутствующий Linux Docker образ |
| `python evals/principal_contracts.py` | 8 / 0 / 0 | Локальные контракты |
| selector / v211 / v212 / security fixtures | 61 + 13 + 19 + 18 / 0 / 0 | Сценарии, не оценки модели |
| profiles / quality / policy / bundles / agents / RU / NeuralDeep registry и importer | 4 + 5 + 5 + 9 + 8 + 4 + 5 + 5 / 0 / 0 | GOD MODE и TURBO проверены отдельно |
| `quick-validate-all-skills.ps1 -Mode fast` и строгий YAML | 416 / 0 / 0 каждый | Индекс, audit и inventory --check, upstream-lock и engineering_memory: код 0 |
| PowerShell parse / Bash syntax | 41 + 4 / 0 / 0 | PSScriptAnalyzer Error и ShellCheck 0.12.0: 0 ошибок |

Инженерные примеры: Python, Node, TS runtime PASS. BLOCKED: tsc,
Go и его fuzz seeds, Rust, C++ и Kotlin — нет нужных компиляторов,
совместимого линкера или настроенного JVM-проекта. Это не PASS.

### Проверка установки

Полный прогон выше относится к d418d3c. После него в компактном проекте
проверка объединённого индекса прошла, но maintenance-evidence не совпал
для пассивных github-research, production-review и селектора. Все три файла
совпали с управляемой базой 9adc22a9. Пробный прогон исправленного updater
предложил ровно три замены, без конфликтов. Отдельная регрессия после
поправки: test_compact_discovery (11), test_installation_update (6),
test_skill_maintenance (19). Проверена независимая защита изменённой копии.
Личная библиотека диагностируется отдельно: в пользовательском активном
навыке обнаружены три неверных относительных ссылки и прежним, и новым
валидаторами. Пользовательские файлы не входят в пакет, не исправлялись.

## Что не проверено

Нет hosted CI для локальной ветки, доступа к рекламным данным, живому
MCP-хосту, Bitrix24, 1С, Telegram, Ozon или PostHog. Никаких сравнений моделей.
Статическая привязка URI не валидирует CSP, шаблоны, авторизацию или данные.
Режимы deep, GOD MODE и TURBO могут включать вспомогательные навыки.
Для локальной установки использовать резервную копию и трёхсторонний updater;
не заменять пользовательские настройки и не считать старые активные сессии обновлёнными автоматически.
