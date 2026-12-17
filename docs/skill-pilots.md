# Проверка навыков, 16 декабря 2026

База: `d4deadd7b6f290dee520551a79d7d1f2d8b3e70f`. Рабочая ветка:
`codex/skill-audit-pilots`. Состав библиотеки: 416, новых точек входа нет.
До изменений: 92 теста приложения, 1 пропуск, ошибок нет. Проверки index,
audit, inventory и 31 записи lock прошли, хотя PyYAML отверг заголовок
`agentic-seo-skill`. Описание осталось однострочным для старых загрузчиков;
его ошибочное продолжение сохранено в теле. Других ошибок YAML не было.

## Как читать результаты

Сравнивались инструкции и результат выполнения одного сценария, а не
независимые ответы двух моделей. «До» означает, что исходный текст явно
требовал, а не предел возможностей агента. Размеры ниже: символы тела
SKILL.md без frontmatter, не токены, не полная стоимость с инструментами.
Локальные запуски на Windows; сеть сервисов и реальные аккаунты не нужны.
Внешние SKILL.md, установщики и вспомогательные скрипты не импортировались.
Четыре адаптации: собственные инструкции, [пины и SHA-256](../registry/UPSTREAM_SKILLS_LOCK.json)
относятся к исходным SKILL.md, не к целым репозиториям. Лицензии проверены
на указанных ревизиях, не юридическое заключение.

| Одинаковая задача | До | После и решение | Символы |
|---|---|---|---:|
| [Microsoft CLI](https://github.com/microsoft/playwright-cli/blob/d959ce0253a77c2d3762a7d723991c27b42911b4/skills/playwright-cli/SKILL.md), Apache-2.0, кнопка Save | Сессия, snapshot, артефакты и закрытие без последовательности команд | Опциональный локальный replay: изоляция, свежий ref, проверка состояния и trace. Нет подключения личного профиля | 786 → 1505 |
| [Anthropic MCP Builder](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/mcp-builder/SKILL.md), Apache-2.0 в skills/mcp-builder/LICENSE.txt, остаток A | Входы, проверка результата, handshake, отмена, права | Для нового read tool: схема, публичная проекция, текстовый дубль и независимое ожидаемое значение. Ограничения транспорта и доступа сохранены | 446 → 1133 |
| [Supabase](https://github.com/supabase/agent-skills/blob/c9be0e931b7930f7d02126d04774d904c381e7d7/skills/supabase-postgres-best-practices/SKILL.md), MIT, первые пять pending | План, параметры, запись и блокировки | Только PostgreSQL: сравнение индекса и generic plan с откатом; не переносить в другие СУБД | 841 → 1420 |
| [Marketing Skills](https://github.com/coreyhaines31/marketingskills/blob/913b9028f33948979784d5fe012f604d42eb9b7c/skills/seo-audit/SKILL.md), MIT, две локали | Три проблемы выявляются штатными скриптами | Сверка технического и международного чек-листов не добавила находок. Оставлен technical-seo-audit, без автоматической публикации | 419 → 419 |
| [Google Ads](https://github.com/google/skills/blob/1314e65b4119ad08930ea759af5df8dfb25b13b8/skills/ads/google-ads-api-account-diagnostics/SKILL.md), Apache-2.0, сравнение клиента B | Требует подтвердить счёт и периоды, не даёт запросов | Опциональный генератор четырёх SELECT на стандартном Python. Никаких API, прав на изменение ставок и бюджетов | 465 → 1244 |

### Воспроизведение

1. **Браузер, живой локальный запуск.** Временная установка
   `@playwright/cli@0.1.26`, Chrome, Node 24.16.0. Отдать на 127.0.0.1
   `<button onclick="this.textContent='Saved'">Save</button>`.
   Выполнить [последовательность CLI](../.codex/skills/playwright-cli-task-workflow/SKILL.md).
   Сессия packpilot: Save → Saved, before.yaml и after.yaml, trace 15061 байт,
   network 1989 байт, close 0. Не предполагать ZIP или постоянный ref.
2. **MCP, фикстура** McpReadFixture в [тестах](../tests/test_skill_pilots.py).
   Для A ожидается 7. Значение 8 формально целое, но проваливает проверку
   ответа. Расходящиеся представления и лишнее поле отвергнуты; неверная
   область доступа и отмена не возвращают данные. Это проверка проекции,
   не валидатор всего JSON Schema, не тест реального SDK или транспорта.
3. **SQL, живой PostgreSQL WASM** через временный `@electric-sql/pglite@0.6.3`.
   На пустой одноразовой БД выполнить последовательно:

   ```sql
   CREATE TABLE orders(id int, status text);
   INSERT INTO orders SELECT i, CASE WHEN i%100=0 THEN 'pending' ELSE 'done' END
   FROM generate_series(1,10000) i;
   ANALYZE orders;
   EXPLAIN SELECT id FROM orders WHERE status='pending' ORDER BY id LIMIT 5;
   CREATE INDEX pending_orders ON orders(id) WHERE status='pending';
   ANALYZE orders;
   EXPLAIN SELECT id FROM orders WHERE status='pending' ORDER BY id LIMIT 5;
   SET plan_cache_mode=force_generic_plan;
   PREPARE q(text) AS SELECT id FROM orders WHERE status=$1 ORDER BY id LIMIT 5;
   EXPLAIN EXECUTE q('pending');
   ```

   Seq Scan + Sort → Index Only Scan → Seq Scan + Sort. Оба литеральных
   SELECT без EXPLAIN: 100,200,300,400,500. Не замер скорости или блокировок.
4. **SEO, подмена HTTP-ответов**, beautifulsoup4 4.15.0 и requests 2.34.2.
   В scripts навыка seo вызвать indexability_matrix.evaluate для
   https://example.test/en с HTTP 200 text/html, пустыми robots и sitemap.
   HTML: meta robots=noindex, canonical и alternate de → /de, alternate
   en → /en (абсолютные URL). Передать теги в hreflang_checker.check_return_tags
   с verify_remote=True, подменив fetch_html ответом /de без ссылок.
   Получены два blockers и Missing return tag. Это не наблюдение индекса Google.
5. **GAQL, офлайн**: передать JSON через stdin в
   `python .codex/skills/google-ads-account-audit/scripts/periods.py`:

   ```json
   {"clients":["A","B"],"target":"B","today":"2024-03-05","start":"2024-02-27","end":"2024-03-04"}
   ```

   B, 27.02–04.03 и 20.02–26.02 включительно. В каждом окне стоимость и
   действия разделены. Менеджер вне списка, неоднозначность и незакрытый
   период отклонены. Список клиентов даёт оператор; это не проверка полномочий.
   Синтаксис и совместимость полей у конкретной версии API перед запуском
   проверяются отдельно, отчёты не запрашивались.

## Нашла сама

Тесты `PilotProfiles` проверяют инженерный результат маршрутизации, установку,
лимит и конфликт при повторной установке. Последний столбец ниже — отдельные
локальные примеры для проверки методики, не автоматическая оценка ответов ИИ.

| Запрос | Первый навык до → после | Опыт и проверяемый результат |
|---|---|---|
| client AI streaming disconnect | promptfoo-evals-redteam-ci → site-api-integration-boundaries | Node AbortController, once-listener, chunk → abort дважды → late → success. При проверке signal.aborted остаются chunk и один cleanup; не свидетельство остановки биллинга |
| GitHub Actions failed PR checks | github-research → ci-failure-triage | Временный Git: база count=1, в ветке assert count==1, база меняется на 100. python -B check.py: head 0, после merge 1. Не путать эти SHA |
| Telegram webhook redelivery | telegram-bot-solution-architecture → telegram-bot-api-reliability | SQLite, уникальный ключ (bot, update_id), INSERT OR IGNORE для A:42, A:42, B:42, A:41 → 3 строки, включая опоздавшую |
| Bitrix24 crm.deal.list pagination / 1С OData обмен заказами / Ozon Seller API orders pagination | record-replay-skill-miner или codebase-map-indexer → api-contract-test-generator | SQLite, страницы AB, повтор AB и BC: три ключа у каждого из двух tenants, не шесть. Контракт курсора сверять по версии; не универсальный коннектор |
| AI search GEO audit | codex-subagent-orchestration → ai-search-geo-audit | Ссылка, упоминание, таймаут: 1 из 2 наблюдений, 1 нет данных. Отделено от проверки доступности страниц и PPC-географии |

Первоисточники для сверки: [AI SDK](https://ai-sdk.dev/docs/advanced/stopping-streams),
[GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows),
[Telegram](https://core.telegram.org/bots/api), [Bitrix24](https://apidocs.bitrix24.com/api-reference/crm/deals/crm-deal-list.html),
[1C](https://1c-dn.com/library/tutorials/1c_enterprise_administrator_guide_file_mode_8_3_27/),
[Ozon](https://docs.ozon.ru/api/seller/en/), [PostgreSQL](https://www.postgresql.org/docs/16/indexes-partial.html),
[локализованные страницы](https://developers.google.com/search/docs/specialty/international/localized-versions).

## Остальная очередь

74 позиции (27 условных замен и 47 дополнений) соответствуют 78 связям с
58 уникальными закреплёнными файлами. Для непилотных источников проверены
доступность и структура, не полный аудит кода, лицензий или качества.
Решения о невнедрении до появления воспроизводимого преимущества:

- Программирование, CI: uv, фоновые очереди, Fastify и Kubernetes требуют
  целевого стека; gh-fix-ci и gh-address-comments уже есть в PR review.
- AI/MCP: не подключать миграции приложений или субагентов по слову MCP;
  нужен подтверждённый хост, протокол и отдельный сценарий.
- SEO/GEO: один ai-seo предлагается сразу двум навыкам, schema тоже двум.
  Не дублировать широкие инструкции и не вытеснять детерминированные проверки.
- Реклама: настройка MCP и загрузка событий не нужны для диагностики.
  Не заменять Yandex Direct универсальной рекламной методикой.
- Figma, web, 3D, mobile: без макета, ассета, метрик кадра или проекта Expo
  преимущество не установлено. EAS не заменяет проверку Telegram Mini Apps.
- Не добавлены общие коннекторы заказов и новые провайдеры: синтетические
  повторы не доказывают совместимость конкретной конфигурации или лицензии.

## Проверка и откат

Локально: Python 3.13, Windows. После изменений:

| Проверка | Результат |
|---|---|
| `python -m unittest discover -s tests -v` | 0: 98 прошли, пропущен только Unix bootstrap |
| `python -m unittest discover -s benchmarks -p "test_*.py" -v` | 0: 25 прошли, 2 пропуска (Linux descriptors и Docker sandbox) |
| `skill_catalog.py index`, `audit`, `skill_maintenance.py inventory` с параметрами CI и `--check` | 0 каждый; 416 манифестов, 0 структурных ошибок |
| `python scripts/skill_maintenance.py upstream-lock`, `python scripts/engineering_memory.py`, `python evals/principal_contracts.py` | 0 каждый; 35 записей, без продвижения записей памяти, 8 тестов контрактов |
| Скрипты validate-*, test-srednoff-os-* из CI, quick-validate-all-skills fast | 0 каждый, включая 61 сценарий селектора, security, v211/v212 и GOD MODE |
| Синтаксис 41 PowerShell и 4 Bash, PSScriptAnalyzer Error, ShellCheck 0.12.0 | Ошибок нет |
| `python scripts/validate_engineering_examples.py` | 0, PARTIAL: Python, Node, TS runtime прошли. Нет tsc, Go, rustc, совместимой пары clang++/linker и настроенного Kotlin/JVM проекта |

GitHub Actions и Ubuntu не запускались. Не выдавать локальный запуск
за проверку релиза. Конфигурация MCP для интеграционных тестов в профиле
с отдельным HOME должна существовать также в `$HOME/.codex/config.toml`:
проверка v211 смотрит CODEX_HOME, а инвентаризация по умолчанию использует HOME.

`pwsh -NoProfile -File scripts/srednoff-os-doctor.ps1 -ProjectPath . -RunEvals -Json`:
0, 49 OK / 0 WARN / 0 FAIL при временном USERPROFILE, унаследованном
CODEX_HOME и синтетических секциях mcp_servers.magic и magic.env без ключей.
До добавления тестовой конфигурации этот запуск завершился с кодом 1.
Без evals во временном HOME: 35 OK. Обход исторических сессий в таком
окружении не выполняется. В обычном HOME запуски с evals и без остановлены
через 485 и 503 секунды соответственно: результат неизвестен. Скрипт
рекурсивно обходит Documents/Codex; точное место задержки не установлено.

Из корня после установки PyYAML 6.0.3 в тестовую среду:
`python -m unittest discover -s tests -p "test_skill*.py" -v`.
Для сравнения профилей на каждой ревизии запустить
`python scripts/skill_catalog.py profile --project <empty-dir> --brief "<query>" --budget balanced --max-skills 4 --max-entrypoint-chars 8000 --install`
с новым временным каталогом для каждого запроса. Проверено 13 положительных
и 11 соседних сценариев. Максимум среди положительных: 4 навыка, 7456
символов. Ранее установленные навыки не удаляются, это не глобальный лимит.
Изменённый пользователем SKILL.md вызывает отказ без перезаписи.

Изменений установленного профиля нет. Для возврата к базе аудита без
переписывания истории: в чистом дереве `git switch --detach d4deadd7b6f290dee520551a79d7d1f2d8b3e70f`.
Вернуться к изменениям: `git switch codex/skill-audit-pilots`.
Локальный main старше базы; он не изменён.
