#!/usr/bin/env python3
"""Select a token-aware capability shortlist without loading the catalog into model context."""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
from collections import Counter
from collections.abc import Iterable
from pathlib import Path


IGNORE_DIRS = {
    ".agents",
    ".claude",
    ".git",
    ".codex",
    ".agent",
    ".next",
    ".turbo",
    ".venv",
    "__pycache__",
    "coverage",
    "dist",
    "build",
    "node_modules",
    "vendor",
}

KEY_FILES = {
    "README.md",
    "package.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "package-lock.json",
    "pyproject.toml",
    "requirements.txt",
    "Cargo.toml",
    "go.mod",
    "Dockerfile",
    "docker-compose.yml",
    "vercel.json",
    "netlify.toml",
    "next.config.js",
    "next.config.ts",
    "vite.config.js",
    "vite.config.ts",
    "tailwind.config.js",
    "tailwind.config.ts",
    "playwright.config.ts",
    "vitest.config.ts",
    "pytest.ini",
    "appsscript.json",
    ".clasp.json",
    "foundry.toml",
    "hardhat.config.ts",
    "robots.txt",
    "sitemap.xml",
}

RISK_TERMS = {
    "auth",
    "security",
    "payment",
    "billing",
    "production",
    "deploy",
    "migration",
    "database",
    "privacy",
    "seo",
    "ads",
    "ppc",
    "crypto",
    "wallet",
    "smart contract",
    "launch",
}

BUDGET_QUOTAS = {
    "lean": {1: 0.80, 2: 0.20, 3: 0.00},
    "balanced": {1: 0.50, 2: 0.40, 3: 0.10},
    "deep": {1: 0.35, 2: 0.45, 3: 0.20},
    "turbo": {1: 0.20, 2: 0.45, 3: 0.35},
}

GROUP_CONTEXT_COST = {
    1: 0.35,
    2: 1.00,
    3: 2.40,
}

GROUP_VALUE_MULTIPLIER = {
    1: 1.10,
    2: 1.65,
    3: 2.30,
}

DOMAIN_INTENT_TERMS = {
    "ai-llm-agents-rag": (
        "llm",
        "agent",
        "agents",
        "rag",
        "eval",
        "evals",
        "redteam",
        "red-team",
        "promptfoo",
        "prompt evaluation",
        "system prompt",
        "system prompts",
        "prompt leak",
        "prompt leaks",
        "leaked prompt",
        "fable 5",
        "fable5",
        "external prompt",
        "instruction migration",
        "prompt repository",
        "agent workflow",
        "guardrail",
    ),
    "testing-qa-quality": (
        "test",
        "tests",
        "testing",
        "qa",
        "regression",
        "ci gate",
        "quality gate",
        "eval",
        "evals",
    ),
    "repo-intake-context": (
        "selector",
        "skill selector",
        "capability",
        "capabilities",
        "kernel",
        "routing",
        "roi",
        "token roi",
    ),
    "research-competitive-intel": (
        "source ranking",
        "source-rank",
        "benchmark",
        "compare sources",
        "github research",
        "top sources",
    ),
    "integration-api-connectors": (
        "mcp",
        "model context protocol",
        "mcp server",
        "mcp servers",
        "mcp protocol migration",
        "mcp 2026-07-28",
        "stateless mcp",
        "server/discover",
        "mcp sdk v2",
        "mcp tasks extension",
        "skill://index.json",
        "mcp app",
        "mcp apps",
        "sep-1865",
        "mcp-ui",
        "openai apps sdk",
        "agentic ui",
        "tool dashboard",
        "tool-driven workflow",
        "connector",
        "connectors",
    ),
    "security-appsec": (
        "mcp security",
        "tool poisoning",
        "prompt injection",
        "oauth scopes",
        "least privilege",
        "destructive action",
        "data exfiltration",
        "nsa mcp",
        "mcp skills",
        "remote skill archive",
        "remote skill supply chain",
    ),
    "devops-ci-cd-release": (
        "github agentic workflows",
        "github agentic workflow",
        "gh aw",
        "agentic workflow",
        "agentic workflows",
        "safe outputs",
        "compiled workflow",
    ),
    "web-design-visual-ui": (
        "ui",
        "ux",
        "ui/ux",
        "web design",
        "landing",
        "component",
        "components",
        "ui kit",
        "shadcn",
        "21st",
        "magic ui",
        "design brief",
    ),
    "creative-design-systems": (
        "design system",
        "design tokens",
        "visual direction",
        "brand",
        "theme",
        "source ranking",
        "ui kit",
    ),
    "three-d-web-xr-graphics": (
        "3d",
        "3d web",
        "three.js",
        "r3f",
        "react three fiber",
        "webgl",
        "webgpu",
        "gltf",
        "glb",
        "3d asset",
        "3d assets",
        "model-viewer",
        "babylon",
        "shader",
    ),
}

SUPPORT_DOMAINS = {
    "repo-intake-context",
    "testing-qa-quality",
    "security-appsec",
    "observability-incident",
}

DOMAIN_SKILL_HINTS = {
    "repo-intake-context": [
        "codebase-map-indexer",
        "source-driven-development",
        "monorepo-boundary-architecture",
        "skill-catalog-orchestrator",
        "record-replay-skill-miner",
    ],
    "ai-llm-agents-rag": [
        "external-prompt-pattern-miner",
        "promptfoo-evals-redteam-ci",
        "agents-sdk-production-workflow",
        "codex-subagent-orchestration",
        "ai-evals-regression-suite",
        "rag-evaluation-agent",
        "context-engineering",
        "ai-sdk",
    ],
    "observability-incident": [
        "observability-instrumentation",
        "sre-incident-commander-agent",
        "performance-sre-agent",
    ],
    "performance-optimization": [
        "performance-optimization",
        "core-web-vitals-frontend",
        "performance-sre-agent",
    ],
    "research-competitive-intel": [
        "github-research",
        "source-ranking-roi-selector",
        "skill-catalog-orchestrator",
        "record-replay-skill-miner",
        "codex-subagent-orchestration",
        "content-strategist-agent",
    ],
    "integration-api-connectors": [
        "mcp-protocol-migration",
        "mcp-apps-ui-workflow",
        "mcp-integration-builder",
        "mcp-security-review",
        "agents-sdk-production-workflow",
        "source-ranking-roi-selector",
    ],
    "security-appsec": [
        "mcp-security-review",
        "prompt-injection-defense",
        "prompt-security-agent",
        "security-reviewer-agent",
    ],
    "devops-ci-cd-release": [
        "github-agentic-workflows-safety",
        "ci-cd-automation",
        "ci-failure-triage",
        "app-ci-cd-release-automation",
    ],
    "web-design-visual-ui": [
        "design-brief-autogenerator",
        "source-ranking-roi-selector",
        "ui-component-source-router",
        "design-brief-intake-router",
        "visual-regression-design-gate",
    ],
    "creative-design-systems": [
        "source-ranking-roi-selector",
        "design-brief-autogenerator",
        "design-token-compiler",
        "brand-theme-factory",
    ],
    "three-d-web-xr-graphics": [
        "source-ranking-roi-selector",
        "3d-experience-brief-intake",
        "three-vs-babylon-vs-model-viewer",
        "gltf-optimization-pipeline-v2",
        "3d-performance-budget-gate",
        "webgl-performance-agent",
    ],
}

WORKFLOW_DOMAINS = {
    "react-server-client-boundary-audit": ["frontend-ui-engineering","backend-api-services","databases-storage","security-appsec","devops-ci-cd-release","package-release-supply-chain"],
    "nextjs-cache-invalidation-contracts": ["frontend-ui-engineering","backend-api-services","databases-storage","security-appsec","devops-ci-cd-release","package-release-supply-chain"],
    "postgres-lock-budget-migrations": ["databases-storage","data-engineering-analytics"],
    "dependency-reachability-triage": ["security-appsec","package-release-supply-chain"],
    "oidc-release-provenance": ["devops-ci-cd-release","package-release-supply-chain","security-appsec"],
    "design-token-drift-ci": ["web-design-visual-ui","creative-design-systems","ui-ux-research-product","accessibility-inclusive-design","testing-qa-quality","browser-automation-scraping"],
    "browser-annotation-feedback-loop": ["web-design-visual-ui","creative-design-systems","ui-ux-research-product","accessibility-inclusive-design","testing-qa-quality","browser-automation-scraping"],
    "content-layout-stress-fixtures": ["web-design-visual-ui","creative-design-systems","ui-ux-research-product","accessibility-inclusive-design","testing-qa-quality","browser-automation-scraping"],
    "variable-font-loading-budget": ["web-design-visual-ui","creative-design-systems","ui-ux-research-product","accessibility-inclusive-design","testing-qa-quality","browser-automation-scraping"],
    "accessible-data-visualization": ["web-design-visual-ui","creative-design-systems","ui-ux-research-product","accessibility-inclusive-design","testing-qa-quality","browser-automation-scraping"],
    "blender-procedural-geometry-contracts": ["three-d-web-xr-graphics"],
    "blender-topology-uv-quality": ["three-d-web-xr-graphics"],
    "gltf-validation-release-gate": ["three-d-web-xr-graphics"],
    "texture-compression-device-matrix": ["three-d-web-xr-graphics"],
    "webgl-resource-lifecycle": ["three-d-web-xr-graphics"],
    "ads-mcp-tool-permission-diff": ["ppc-growth-marketing"],
    "google-ads-offline-conversion-reconciliation": ["ppc-growth-marketing"],
    "ppc-geo-placement-drift-audit": ["ppc-growth-marketing"],
    "consent-signal-test-matrix": ["ppc-growth-marketing"],
    "advertising-creative-rights-inventory": ["ppc-growth-marketing"],
}


DIRECT_SKILL_ALIASES = [
    # Concrete programming tasks need a practical workflow, not generic repo signals.
    ("test-driven-development", ("python regression test", "регрессионный тест python", "typescript unit test", "go unit test", "юнит-тест typescript", "юнит-тест go")),
    ("refactoring-coach-agent", ("rename variable", "rename a variable", "variable rename", "переименуй переменную", "переименование переменной")),
    ("docs-information-architect-agent", ("readme typo", "typo in readme", "readme example", "опечатка readme", "опечатку в readme", "пример в readme")),
    ("frontend-ui-engineering", ("css button", "button css", "кнопка css", "кнопку css")),
    ("python-dataclasses-pydantic-validation", ("pydantic response", "ответ pydantic", "сериализация pydantic")),
    ("database-schema-migration-auditor", ("postgresql backfill", "postgresql rolling backfill", "postgres backfill", "бэкфилл postgresql", "бэкфилл postgres")),
    ("search-indexing-rag", ("rag retrieval", "поиск rag", "извлечение rag")),
    ("observability-instrumentation", ("opentelemetry",)),
    ("node-package-release-engineering", ("npm package exports", "npm pack tarball", "экспорты npm пакета")),
    ("background-jobs-queues", ("queue redelivery", "повторная доставка очереди")),
    ("data-import-export-pipeline", ("csv import", "import csv", "импорт csv")),
    ("ai-evals-regression-suite", ("llm paired eval", "парные eval llm")),
    ("data-table-grid-ux", ("keyboard-accessible react data table", "react data table keyboard", "react accessible data table", "react таблица с клавиатурой")),
    ("ci-failure-triage", ("ci failure", "ci error", "failed ci", "ошибка ci", "падает ci",
                           "failed pr checks", "failing pr checks", "github actions failure",
                           "упали проверки pr", "упал github actions")),
    ("ci-cd-automation", ("ci configuration", "ci config", "конфиг ci", "настрой ci")),
    ("pr-review-response-agent", ("address pr comments", "ответь на замечания pr")),
    ("technical-seo-audit", ("seo audit canonical", "аудит seo", "проверь seo", "technical seo audit",
                             "технический seo-аудит", "аудит индексации", "seo and ppc")),
    ("ppc-strategist-agent", ("ppc audit", "аудит ppc", "seo и ppc", "seo and ppc")),
    ("seo", ("github repository seo", "github repo seo", "seo аудит репозитория", "bundled seo checks")),
    ("ai-search-geo-audit", ("ai search geo audit", "ai search citations", "цитируемость в ии")),
    ("google-ads-account-audit", ("google ads account audit", "google ads account diagnostics",
                                  "аудит google ads", "аудит аккаунта google ads")),
    ("mcp-integration-builder", ("build mcp server", "build an mcp server", "create mcp tool",
                                 "mcp server tool", "создать mcp-сервер", "создай mcp-инструмент")),
    ("telegram-bot-api-reliability", ("telegram webhook redelivery", "telegram webhook retry",
                                       "telegram update_id", "дубли telegram webhook")),
    ("react-server-client-boundary-audit", ("rsc data boundary", "react server client boundary audit")),
    ("nextjs-cache-invalidation-contracts", ("next.js cache consistency", "nextjs cache invalidation contracts")),
    ("postgres-lock-budget-migrations", ("postgresql lock budget", "postgres lock budget migrations")),
    ("dependency-reachability-triage", ("dependency reachability", "dependency reachability triage")),
    ("oidc-release-provenance", ("oidc release provenance", "oidc release provenance")),
    ("design-token-drift-ci", ("design token drift", "design token drift ci")),
    ("browser-annotation-feedback-loop", ("browser annotation feedback", "browser annotation feedback loop")),
    ("content-layout-stress-fixtures", ("layout stress fixtures", "content layout stress fixtures")),
    ("variable-font-loading-budget", ("font loading budget", "variable font loading budget")),
    ("accessible-data-visualization", ("accessible chart alternative", "accessible data visualization")),
    ("blender-procedural-geometry-contracts", ("procedural geometry contract", "blender procedural geometry contracts")),
    ("blender-topology-uv-quality", ("topology uv review", "blender topology uv quality")),
    ("gltf-validation-release-gate", ("gltf validator release", "gltf validation release gate")),
    ("texture-compression-device-matrix", ("texture device matrix", "texture compression device matrix")),
    ("webgl-resource-lifecycle", ("gpu resource lifecycle", "webgl resource lifecycle")),
    ("ads-mcp-tool-permission-diff", ("ads mcp tool drift", "ads mcp tool permission diff")),
    ("google-ads-offline-conversion-reconciliation", ("offline conversion reconciliation", "google ads offline conversion reconciliation")),
    ("ppc-geo-placement-drift-audit", ("ppc placement drift", "ppc geo placement drift audit")),
    ("consent-signal-test-matrix", ("consent signal matrix", "consent signal test matrix")),
    ("advertising-creative-rights-inventory", ("creative rights inventory", "advertising creative rights inventory")),
    ("react-composition-contracts", ("compound components", "boolean props", "react composition")),
    ("react-performance-investigation", ("react performance", "react waterfall", "nextjs performance")),
    ("playwright-cli-task-workflow", ("playwright cli", "playwright-cli")),
    ("blender-web-asset-authoring", ("blender", "blend to glb", "моделирование blender")),
    ("google-ads-mcp-reporting", ("google ads mcp", "gaql")),
    ("agent-model-upgrade-evals", ("model upgrade evals", "skill model compatibility", "skill behavior evals")),
    ("alembic-migration-workflows", ("alembic migration", "alembic autogenerate", "alembic heads")),
    ("pytest-fixtures-and-parametrization", ("pytest fixture", "pytest fixtures", "pytest parametrize")),
    ("python-async-await-patterns", ("asyncio", "python taskgroup", "python cancellation")),
    ("sqlalchemy-orm-patterns", ("sqlalchemy", "orm n+1", "detached instance")),
    ("python-packaging-pyproject-poetry-uv", ("python packaging", "poetry lock", "uv sync")),
    ("python-profiling-cprofile-pyspy", ("cprofile", "py-spy")),
    ("memory-leak-detection-python", ("python memory leak", "tracemalloc")),
    ("structured-logging-python", ("python structured logging", "structlog")),
    ("docker-compose-local-dev-environments", ("docker compose", "compose healthcheck")),
    ("dockerfile-best-practices-python", ("python dockerfile", "python container image")),
    ("github-actions-python-ci-pipeline", ("python github actions", "python ci pipeline")),
    ("kubernetes-deployment-manifests-basics", ("kubernetes deployment", "kubernetes rollout")),
    ("python-typing-and-mypy-strictness", ("mypy", "python strict typing")),
    ("python-dataclasses-pydantic-validation", ("pydantic validation", "python dataclass")),
    ("python-debugger-pdb-production-debugging", ("python pdb", "pdb breakpoint")),
    ("legacy-python-codebase-modernization", ("legacy python", "python modernization")),
    ("no-ai-slop", ("edit prose", "audit writing", "human writing")),
    (
        "webflow-mcp-site-governance",
        ("webflow mcp", "webflow designer mcp", "webflow cms mcp", "webflow api mcp"),
    ),
    (
        "figma-mcp-design-system-delivery",
        ("figma mcp", "figma code connect", "figma design system mcp", "figma canvas mcp"),
    ),
    (
        "storybook-mcp-component-validation",
        ("storybook mcp", "storybook component validation", "storybook design tokens"),
    ),
    (
        "playwright-mcp-visual-qa",
        ("playwright mcp", "playwright mcp visual qa", "browser mcp qa", "mcp browser testing"),
    ),
    (
        "threejs-mcp-apps-preview",
        ("threejs mcp app", "three.js mcp app", "mcp apps threejs", "mcp 3d preview"),
    ),
    (
        "webgpu-tsl-rendering-fallback",
        ("webgpu tsl", "three webgpu renderer", "webgpu webgl2 fallback", "tsl shader"),
    ),
    (
        "yandex-direct-v501-operations",
        (
            "yandex direct api",
            "direct api v501",
            "yandex direct v501",
            "unified campaign api",
            "unifiedcampaign",
            "unifiedadgroup",
            "epk api",
            "yandex metrika api",
            "yandex wordstat api",
            "яндекс директ api",
            "директ api v501",
            "директ v501",
            "епк api",
            "единая перфоманс кампания api",
            "метрика api",
            "wordstat api",
        ),
    ),
    (
        "yandex-direct-account-audit",
        ("yandex direct", "yandex.direct", "яндекс директ", "директ аудит"),
    ),
    (
        "yandex-direct-query-negative-mining",
        ("yandex direct negatives", "yandex negative keywords", "минус-слова директ", "поисковые запросы директ"),
    ),
    (
        "meta-ads-account-audit",
        ("meta ads", "facebook ads", "instagram ads", "мета реклама", "фейсбук реклама"),
    ),
    (
        "meta-ads-capi-deduplication",
        ("conversions api", "meta capi", "facebook capi", "конверсии api meta"),
    ),
    (
        "google-ads-conversion-quality",
        ("google ads", "гугл реклама", "гугл адс", "enhanced conversions"),
    ),
    (
        "google-ads-pmax-experiment",
        ("performance max", "pmax", "перформанс макс"),
    ),
    (
        "google-ads-shopping-feed-health",
        ("google shopping feed", "merchant center feed", "фид merchant center", "товарный фид google"),
    ),
    (
        "telegram-bot-solution-architecture",
        ("telegram bot", "телеграм бот", "telegram webhook", "телеграм webhook"),
    ),
    (
        "telegram-mini-app-product-brief",
        ("telegram mini app", "telegram mini apps", "telegram web app", "телеграм мини апп", "телеграм миниапп", "tma"),
    ),
    (
        "telegram-mini-app-init-data-authentication",
        ("telegram initdata", "telegram init data", "initdata", "init data validation", "валидация initdata"),
    ),
    (
        "search-console-performance-triage",
        ("search console", "google search console", "gsc", "гугл search console"),
    ),
    (
        "seo-structured-data-validation",
        ("structured data", "schema markup", "json-ld", "структурированные данные", "микроразметка"),
    ),
    (
        "seo-log-file-crawl-analysis",
        ("seo log file", "crawl log", "логи краулера", "лог-файлы seo"),
    ),
    (
        "site-platform-architecture",
        ("build a website", "website architecture", "создать сайт", "сайтостроение", "архитектура сайта"),
    ),
    (
        "site-content-model-cms",
        ("cms content model", "cms architecture", "контентная модель", "cms сайта"),
    ),
    (
        "site-production-launch-gate",
        ("website launch", "site launch", "production launch", "запуск сайта", "релиз сайта"),
    ),
    (
        "external-prompt-pattern-miner",
        (
            "system prompt repository",
            "system prompt repositories",
            "system prompt leak",
            "system prompt leaks",
            "prompt leak",
            "prompt leaks",
            "leaked prompt",
            "prompt dump",
            "prompt dumps",
            "external prompt",
            "external prompts",
            "fable 5",
            "fable5",
            "claude fable",
            "vendor prompt",
            "prompt repository",
            "prompt repositories",
            "migrate prompt patterns",
            "agent instruction migration",
        ),
    ),
    (
        "promptfoo-evals-redteam-ci",
        (
            "promptfoo",
            "promptfoo eval",
            "promptfoo evals",
            "promptfoo redteam",
            "promptfoo red-team",
            "redteam",
            "red-team",
            "llm eval ci",
            "prompt evaluation",
        ),
    ),
    (
        "record-replay-skill-miner",
        (
            "record replay",
            "record & replay",
            "record-and-replay",
            "replay capture",
            "demonstration into reusable skill",
            "workflow into reusable skill",
            "repeated workflow",
        ),
    ),
    (
        "codex-subagent-orchestration",
        (
            "subagent",
            "subagents",
            "custom agent",
            "custom agents",
            "context contract",
            "merge protocol",
        ),
    ),
    (
        "agents-sdk-production-workflow",
        (
            "openai agents sdk",
            "openai agent sdk",
            "agents sdk python",
            "agents sdk javascript",
            "agents sdk typescript",
            "runstate addinput",
            "runstate add_input",
            "durable pending input",
            "sandbox mount credential",
            "tool replay approval",
            "agents.testing",
            "@openai/agents/testing",
            "scriptedmodel",
            "scriptedsandboxsession",
            "scripted sandbox session",
        ),
    ),
    (
        "codex-plugin-governance",
        (
            "codex plugin",
            "codex plugins",
            "agent plugin",
            "agent plugins",
            "plugin manifest",
            "plugin marketplace",
            "plugin directory",
            "workspace plugin",
            "plugin publishing",
            "executor-provided skill",
        ),
    ),
    (
        "mcp-protocol-migration",
        (
            "mcp protocol migration",
            "mcp 2026-07-28",
            "2026-07-28 mcp",
            "stateless mcp",
            "server/discover",
            "mcp-session-id",
            "mcp sdk v2",
            "mcp tasks extension",
        ),
    ),
    (
        "mcp-apps-ui-workflow",
        (
            "mcp app",
            "mcp apps",
            "sep-1865",
            "interactive mcp ui",
            "agentic ui",
            "mcp-ui",
            "openai apps sdk migration",
            "tool dashboard",
        ),
    ),
    (
        "mcp-security-review",
        (
            "mcp security",
            "model context protocol security",
            "tool poisoning",
            "mcp threat model",
            "mcp threat modeling",
            "nsa mcp",
            "mcp prompt injection",
            "mcp skills",
            "skill://index.json",
            "remote skill archive",
            "remote skill supply chain",
        ),
    ),
    (
        "github-agentic-workflows-safety",
        (
            "github agentic workflow",
            "github agentic workflows",
            "gh aw",
            "gh-aw",
            "agentic workflow markdown",
            "compiled workflow lock",
            "safe outputs",
        ),
    ),
    (
        "agent-instruction-migration",
        (
            ".agent.md",
            "github copilot custom agent",
            "github copilot custom agents",
            "vscode custom agent",
            "vs code custom agent",
            ".instructions.md",
            ".chatmode.md",
            "chatmode migration",
        ),
    ),
    (
        "source-ranking-roi-selector",
        (
            "source ranking",
            "source-rank",
            "ui kit",
            "ui kits",
            "3d asset",
            "3d assets",
            "design source",
            "component source",
        ),
    ),
    (
        "design-brief-autogenerator",
        (
            "design brief",
            "brief before ui",
            "brief before 3d",
            "autogenerate brief",
            "autogenerated brief",
            "ui/ux brief",
        ),
    ),
]


def default_codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower())


def contains_term(haystack: str, term: str) -> bool:
    term = normalize(term)
    if not term:
        return False
    if re.fullmatch(r"[a-z0-9]+", term) and (len(term) <= 3 or term in {"aria", "rust"}):
        return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", haystack) is not None
    return term in haystack


def tokenize(text: str) -> set[str]:
    return {
        item
        for item in re.findall(r"[a-z0-9]+", text.lower())
        if len(item) > 1 and item not in {"and", "the", "for", "with", "from", "into", "this", "that"}
    }


def safe_read(path: Path, max_chars: int = 20000) -> str:
    try:
        if max_chars <= 0:
            return ""
        with path.open(encoding="utf-8", errors="ignore") as stream:
            return stream.read(max_chars)
    except Exception:
        return ""


def walk_project(project: Path, max_files: int = 260, read_snippets: bool = True,
                 *, exclude_paths: Iterable[Path] | None = None) -> tuple[list[str], Counter[str], str]:
    names: list[str] = []
    extensions: Counter[str] = Counter()
    snippets: list[str] = []

    if max_files <= 0 or not project.exists():
        return names, extensions, ""

    excluded = {path.resolve() for path in exclude_paths or ()}
    for root, dirs, files in os.walk(project):
        dirs[:] = sorted(name for name in dirs if name not in IGNORE_DIRS and not name.startswith(".cache"))
        rel_root = Path(root).relative_to(project)
        for file_name in sorted(files):
            path = Path(root) / file_name
            if excluded and path.resolve() in excluded:
                continue
            rel = str((rel_root / file_name) if str(rel_root) != "." else Path(file_name)).replace("\\", "/")
            names.append(rel)
            suffix = Path(file_name).suffix.lower()
            if suffix:
                extensions[suffix] += 1
            if read_snippets and (file_name in KEY_FILES or rel in KEY_FILES):
                snippets.append(f"\n--- {rel} ---\n{safe_read(path)}")
            if len(names) >= max_files:
                return names, extensions, "\n".join(snippets)
    return names, extensions, "\n".join(snippets)


def project_scan_settings(mode: str) -> tuple[int, bool]:
    if mode == "off":
        return 0, False
    if mode == "full":
        return 700, True
    return 260, True


def load_json(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def parse_skill_frontmatter(skill_md: Path) -> dict:
    text = safe_read(skill_md, max_chars=5000)
    name = skill_md.parent.name
    description = ""

    if text.startswith("---"):
        lines = text.splitlines()
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if line.startswith("name:"):
                name = line.split(":", 1)[1].strip().strip('"').strip("'")
            elif line.startswith("description:"):
                description = line.split(":", 1)[1].strip().strip('"').strip("'")

    return {
        "name": name,
        "path": str(skill_md.parent),
        "description": description,
        "has_openai_yaml": (skill_md.parent / "agents" / "openai.yaml").exists(),
        "skill_md_bytes": skill_md.stat().st_size,
    }


def build_skill_index(skills_root: Path) -> list[dict]:
    if not skills_root.exists():
        return []

    items: list[dict] = []
    for skill_md in skills_root.rglob("SKILL.md"):
        if ".system" in skill_md.parts:
            continue
        items.append(parse_skill_frontmatter(skill_md))
    return sorted(items, key=lambda item: (str(item.get("name", "")), str(item.get("path", ""))))


def read_index_rows(skill_index_path: Path) -> list[dict]:
    items = load_json(skill_index_path)
    if not isinstance(items, list):
        raise ValueError(f"invalid skill index: {skill_index_path}")
    if not items:
        raise ValueError(f"empty skill index: {skill_index_path}")
    base = skill_index_path.parent.parent if skill_index_path.parent.name == ".codex" else skill_index_path.parent
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str) or not item["path"].strip():
            raise ValueError(f"invalid skill index entry: {skill_index_path}")
        path = Path(item["path"].replace("\\", "/"))
        if not path.is_absolute():
            item["path"] = str((base / path).resolve())
    return items


def read_discovery_mode(marker: Path) -> str:
    try:
        state = load_json(marker)
    except (OSError, ValueError) as exc:
        raise ValueError(f"invalid compact discovery marker: {marker}") from exc
    if (not isinstance(state, dict) or type(state.get("schema_version")) is not int
            or state["schema_version"] != 1 or state.get("mode") not in ("compact", "legacy")):
        raise ValueError(f"invalid discovery marker: {marker}")
    return state["mode"]


def load_compact_index(skills_root: Path, marker: Path) -> list[dict]:
    library = marker.parent / "library"
    own_index = skills_root.parent / "skill-index.json"
    if not library.is_dir() or not own_index.is_file():
        raise ValueError(f"compact skills root needs its own passive library and skill index: {skills_root}")
    try:
        items = read_index_rows(own_index)
    except (OSError, ValueError) as exc:
        raise ValueError(f"invalid compact skill index: {own_index}") from exc
    if not items:
        raise ValueError(f"empty compact skill index: {own_index}")
    names = set()
    for item in items:
        name = item.get("name")
        folder = Path(str(item.get("path", ""))).resolve()
        if (not isinstance(name, str) or not name.strip() or name in names
                or not isinstance(item.get("description"), str) or not item["description"].strip()
                or not (folder.is_relative_to(skills_root.resolve()) or folder.is_relative_to(library.resolve()))
                or not (folder / "SKILL.md").is_file()):
            raise ValueError(f"invalid or stale compact skill index entry: {own_index}")
        names.add(name)
    return prepare_skill_index(items)


def load_skill_index(skill_index_path: Path, skills_root: Path | None) -> list[dict]:
    if skills_root is not None:
        if not skills_root.is_dir():
            raise ValueError(f"skills root directory does not exist: {skills_root}")
        marker = skills_root.parent / "srednoff-os" / "discovery-profile.json"
        if marker.exists() and read_discovery_mode(marker) == "compact":
            return load_compact_index(skills_root, marker)
        built = build_skill_index(skills_root)
        if not built:
            raise ValueError(f"skills root has no skill manifests: {skills_root}")
        return prepare_skill_index(built)
    if skill_index_path.exists():
        return prepare_skill_index(read_index_rows(skill_index_path))
    return []


def prepare_skill_index(skill_index: list[dict]) -> list[dict]:
    prepared: list[dict] = []
    for skill in skill_index:
        item = dict(skill)
        skill_text = f"{item.get('name', '')} {item.get('description', '')}".lower()
        item["_text"] = skill_text
        item["_tokens"] = tokenize(skill_text)
        item["_name_lower"] = str(item.get("name", "")).lower()
        item["_path_lower"] = str(item.get("path", "")).lower()
        prepared.append(item)
    return prepared


def term_score(term: str, haystack: str) -> int:
    term = normalize(term)
    if not term:
        return 0
    if contains_term(haystack, term):
        if " " in term or len(term) > 8:
            return 3
        return 2
    return 0


def infer_intent_domains(brief_haystack: str) -> set[str]:
    domains: set[str] = set()
    for domain_id, terms in DOMAIN_INTENT_TERMS.items():
        if any(contains_term(brief_haystack, term) for term in terms):
            domains.add(domain_id)
    return domains


def estimate_context_cost(record: dict, budget: str) -> float:
    cost = GROUP_CONTEXT_COST.get(record["group"], 1.0)
    if record["kind"] == "agent":
        cost += 0.35
    if budget == "lean" and record["group"] == 3:
        cost += 1.00
    if budget == "turbo" and record["group"] == 3:
        cost -= 0.25
    return max(cost, 0.20)


def estimate_roi(relevance: float, record: dict, budget: str, intent_match: bool) -> float:
    value = max(relevance, 0.0) * GROUP_VALUE_MULTIPLIER.get(record["group"], 1.0)
    if intent_match:
        value += 4.0
    if record["kind"] == "skill":
        value += 0.75
    if record["group"] == 1:
        value += 1.25
    if budget == "turbo" and record["group"] == 3:
        value += 2.0
    return value / estimate_context_cost(record, budget)


def context_has_risk_signal(brief_haystack: str, project_haystack: str) -> bool:
    return any(contains_term(brief_haystack, term) or contains_term(project_haystack, term)
               for term in RISK_TERMS)


def matches_file_signal(signal: str, file_blob: str, project_haystack: str) -> bool:
    return signal.lower() in file_blob or signal.lower() in project_haystack


def score_record(
    record: dict,
    brief_haystack: str,
    project_haystack: str,
    file_blob: str,
    budget: str,
    intent_domains: set[str],
    risk_present: bool | None = None,
    *,
    term_matches: dict[str, tuple[int, int]] | None = None,
    file_matches: dict[str, bool] | None = None,
) -> float:
    score = 0.0
    for term in record["selection_terms"]:
        # A natural-language count is not evidence that the Three.js library is used.
        if not (record["domain_id"] == "three-d-web-xr-graphics" and term.lower() == "three"):
            brief_score = term_matches[term][0] if term_matches is not None else term_score(term, brief_haystack)
            score += brief_score * 2.4
        project_score = term_matches[term][1] if term_matches is not None else term_score(term, project_haystack)
        score += project_score * 0.65
    for signal in record["file_signals"]:
        if (file_matches[signal.lower()] if file_matches is not None
                else matches_file_signal(signal, file_blob, project_haystack)):
            score += 3.0

    group = record["group"]
    if group == 1:
        score += 1.0
    elif group == 3 and budget == "lean":
        score -= 8.0
    elif group == 3 and budget == "balanced":
        score -= 2.0

    if record["kind"] == "agent" and budget == "lean":
        score -= 1.0

    if group == 3:
        if risk_present is None:
            risk_present = context_has_risk_signal(brief_haystack, project_haystack)
        if risk_present:
            score += 3.0

    intent_match = record["domain_id"] in intent_domains
    if intent_match:
        score += 7.0
    elif intent_domains and record["domain_id"] not in SUPPORT_DOMAINS:
        score -= 2.5

    roi = estimate_roi(score, record, budget, intent_match)
    score += min(4.0, roi / 4.0)

    return score


def group_limits(max_items: int, budget: str) -> dict[int, int]:
    quotas = BUDGET_QUOTAS[budget]
    limits = {group: int(max_items * ratio) for group, ratio in quotas.items()}
    remaining = max_items - sum(limits.values())
    for group in (1, 2, 3):
        if remaining <= 0:
            break
        limits[group] += 1
        remaining -= 1
    return limits


def select_records(
    catalog: list[dict],
    brief_haystack: str,
    project_haystack: str,
    file_names: list[str],
    budget: str,
    max_items: int,
) -> list[tuple[float, dict]]:
    if max_items < 1:
        raise ValueError("max_items must be positive")
    intent_domains = infer_intent_domains(brief_haystack)
    file_blob = "\n".join(file_names).lower()
    risk_present = context_has_risk_signal(brief_haystack, project_haystack)
    # The catalog repeats terms and file signals across thousands of records.
    # Cache only their pure match results for this input snapshot. Keep the
    # per-record accumulation (including repetitions and tie order) unchanged.
    term_matches = {
        term: (term_score(term, brief_haystack), term_score(term, project_haystack))
        for term in dict.fromkeys(term for record in catalog for term in record["selection_terms"])
    }
    file_matches = {
        signal: matches_file_signal(signal, file_blob, project_haystack)
        for signal in dict.fromkeys(signal.lower() for record in catalog for signal in record["file_signals"])
    }
    scored = [
        (score_record(record, brief_haystack, project_haystack, file_blob, budget, intent_domains,
                      risk_present=risk_present, term_matches=term_matches, file_matches=file_matches), record)
        for record in catalog
    ]
    # Stable ties intentionally follow the checked-in catalog's priority order.
    scored.sort(key=lambda item: (item[0], -item[1]["group"], item[1]["kind"] == "skill"), reverse=True)

    limits = group_limits(max_items, budget)
    used_groups = Counter()
    used_slugs: set[str] = set()
    used_domains: Counter[str] = Counter()
    selected: list[tuple[float, dict]] = []
    per_domain_limit = {"lean": 3, "balanced": 4, "deep": 6, "turbo": 8}[budget]
    minimum_score = {"lean": 4.0, "balanced": 3.0, "deep": 2.0, "turbo": 1.0}[budget]

    # Reserve a distinct capability for explicit task domains before repo-wide signals.
    reserved = []
    reserved_domains = set()
    reserved_slugs = set()
    for score, record in scored:
        if (record["domain_id"] in intent_domains and record["domain_id"] not in reserved_domains
                and record["capability_slug"] not in reserved_slugs and score >= minimum_score
                and not (record["group"] == 3 and budget == "lean")):
            reserved.append((score, record))
            reserved_domains.add(record["domain_id"])
            reserved_slugs.add(record["capability_slug"])

    for score, record in reserved + scored:
        if score < minimum_score:
            continue
        group = record["group"]
        if used_groups[group] >= limits[group]:
            continue
        if group == 3 and budget == "lean":
            continue
        if record["capability_slug"] in used_slugs:
            continue
        if used_domains[record["domain_id"]] >= per_domain_limit:
            continue
        selected.append((score, record))
        used_groups[group] += 1
        used_slugs.add(record["capability_slug"])
        used_domains[record["domain_id"]] += 1
        if len(selected) >= max_items:
            break

    if not selected:
        fallback_ids = {
            "repo-intake-context.context-map",
            "repo-intake-context.command-discovery",
            "code-quality-maintainability.pattern-extractor",
            "testing-qa-quality.cheap-regression-selector",
            "security-appsec.static-risk-scan",
        }
        selected = [(99.0, record) for record in catalog if record["id"] in fallback_ids][:max_items]

    return selected


def record_mapping_text(record: dict) -> str:
    return " ".join(
        [
            record["domain_id"],
            record["domain"],
            record["capability_slug"],
            record["title"],
            " ".join(record["selection_terms"]),
        ]
    )


def mapping_terms(record: dict) -> tuple[str, ...]:
    return tuple(value for term in record["selection_terms"] if len(value := normalize(term)) > 4)


def score_skill_mapping(record: dict, skill: dict, record_tokens: set[str],
                        normalized_terms: tuple[str, ...] | None = None) -> int:
    skill_text = str(skill.get("_text", ""))
    if not record_tokens:
        record_tokens = tokenize(record_mapping_text(record))
    skill_tokens = skill.get("_tokens")
    if not isinstance(skill_tokens, set):
        skill_tokens = tokenize(skill_text)
    score = len(record_tokens & skill_tokens)

    skill_name = str(skill.get("_name_lower", skill.get("name", ""))).lower()
    if skill_name in WORKFLOW_DOMAINS and record["domain_id"] not in WORKFLOW_DOMAINS[skill_name]:
        return -100
    for priority, preferred_name in enumerate(DOMAIN_SKILL_HINTS.get(record["domain_id"], [])):
        if skill_name == preferred_name:
            score += 16 - priority
    if record["domain_id"] in skill_name:
        score += 8
    if record["capability_slug"] in skill_name:
        score += 6
    specialized_domains = {
        "ios": "mobile-ios",
        "swiftui": "mobile-ios",
        "android": "mobile-android",
        "kotlin": "mobile-android",
        "seo": "seo-technical-content",
        "sitemap": "seo-technical-content",
        "robots": "seo-technical-content",
        "hreflang": "seo-technical-content",
        "ppc": "ppc-growth-marketing",
        "secrets": "security-appsec",
        "secret": "security-appsec",
        "web3": "crypto-web3-defi",
        "crypto": "crypto-web3-defi",
        "threejs": "three-d-web-xr-graphics",
        "three": "three-d-web-xr-graphics",
        "blender": "three-d-web-xr-graphics",
        "google-ads": "ppc-growth-marketing",
    }
    for hint, domain_id in specialized_domains.items():
        if hint in skill_name and record["domain_id"] != domain_id:
            score -= 8
    for term_norm in mapping_terms(record) if normalized_terms is None else normalized_terms:
        if term_norm in skill_text:
            score += 2
    return score


def map_existing_skills(record: dict, skill_index: list[dict], limit: int = 3) -> list[dict]:
    scored: list[tuple[int, dict]] = []
    record_tokens = tokenize(record_mapping_text(record))
    normalized_terms = mapping_terms(record)
    for skill in skill_index:
        score = score_skill_mapping(record, skill, record_tokens, normalized_terms)
        if score >= 4:
            scored.append((score, skill))
    # Absolute installation directory length is not evidence of relevance.
    scored.sort(key=lambda item: (item[0], item[1].get("name", "")), reverse=True)
    mapped = []
    seen_names: set[str] = set()
    for score, skill in scored:
        name = skill.get("name", "")
        if name in seen_names:
            continue
        mapped.append(
            {
                "score": score,
                "name": name,
                "path": skill.get("path", ""),
                "description": skill.get("description", ""),
            }
        )
        seen_names.add(name)
        if len(mapped) >= limit:
            break
    return mapped


PRINCIPAL_BRIEF_ALIASES = (
    ("staff-debugger-agent", ("root-cause forensics", "race-condition hunter", "async lifecycle")),
    ("test-driven-development", ("regression-first engineering", "red-green proof")),
    ("principal-code-reviewer-agent", ("adversarial diff review",)),
    ("production-review", ("blast-radius analysis",)),
    ("api-contract-test-generator", ("backward-compatibility guardian",)),
    ("cross-language-test-gate", ("cross-sdk parity",)),
    ("source-first-api-verifier", ("mcp protocol conformance", "mcp async lifecycle")),
    ("pr-review-response-agent", ("mcp ci diagnosis", "github checks diagnosis", "review thread resolution")),
)

ENGINEERING_LANGUAGE_RULES = (
    ("api-interface-design", ("webhook", "вебхук"), ("receiver", "endpoint", "handler", "schema", "contract", "validation", "приёмник", "приемник", "обработчик", "схем", "контракт", "валидац")),
    ("background-jobs-queues", ("webhook", "вебхук"), ("redelivery", "retry", "retries", "dedup", "duplicate delivery", "duplicate deliveries", "duplicate event", "out of order", "reverse-order", "reverse order", "stale snapshot", "stale event", "idempotent", "idempotency", "повтор", "не по порядку", "порядок событ", "обратном порядке", "обратный порядок", "устаревшие состояния", "устаревшие снимки", "запоздалые снимки", "дедуплик", "идемпотент", "дубли")),
    ("test-driven-development", ("python", "typescript", "golang", "go"), ("regression test", "failing unit test", "unit test", "регрессионн", "юнит-тест")),
    ("ai-evals-regression-suite", ("llm", "model eval"), ("paired runs", "grader disagreement")),
    ("docs-information-architect-agent", ("readme",), ("typo", "spelling", "runnable example", "usage example", "опечат", "пример")),
    ("database-schema-migration-auditor", ("postgresql", "postgres"), ("backfill", "бэкфилл")),
    ("data-table-grid-ux", ("react",), ("data table keyboard", "accessible data table", "клавиатурную навигацию в таблице", "клавиатурной навигации в таблице")),
    ("staff-debugger-agent", ("posthog",), ("flush", "shutdown", "завершени", "выгрузка очереди")),
    ("analytics-engineer-agent", ("posthog",), ("duplicate", "dedup", "дубл", "дедуплик")),
    ("mcp-security-review", ("mcp",), ("security review", "проверь безопасность", "аудит безопасности")),
    ("google-ads-mcp-reporting", ("google ads", "гугл адс"),
     ("read", "report", "прочитай", "отчёт", "отчет", "покажи данные")),
    ("ppc-budget-bid-optimizer", ("google ads", "гугл адс"),
     ("budget", "bid change", "бюджет", "ставки")),
    ("google-ads-account-audit", ("google ads", "гугл адс"),
     ("change settings", "измени настройки", "ppc audit")),
    ("sql-query-plan-optimizer", ("postgresql", "postgres", "постгрес"),
     ("explain", "query plan", "partial index", "план запроса", "частичный индекс")),
    ("site-api-integration-boundaries", ("ai streaming", "ai sdk", "streamtext", "стриминг ии"),
     ("disconnect", "cancel", "abort", "отмен", "обрыв")),
    ("api-contract-test-generator", ("bitrix24", "битрикс24", "ozon seller api", "1c odata", "1с odata"),
     ("pagination", "пагинац", "обмен заказами", "пропуск заказов", "duplicate orders")),
    ("staff-debugger-agent", ("golang", "go.mod", "goroutines", "goroutine", "go test", "go channel",
                             "go race", "go worker pool", "go concurrency", "go cancellation", "go deadlock",
                             "go typed error", "errors.as", "errors.is"),
     ("goroutine", "concurrency", "channel", "cancel", "race", "deadlock", "leak", "typed error", "errors.as", "errors.is")),
    ("staff-debugger-agent", ("rust", "tokio"),
     ("async", "select", "joinset", "drop", "cancellation", "lifetime", "concurrency", "deadlock",
      "send/sync", "borrow checker", "ownership")),
    ("staff-debugger-agent", ("node", "node.js", "nodejs", "javascript", "typescript"),
     ("sse", "streams", "streaming", "promise", "promises", "abortcontroller", "async", "flush", "backpressure")),
    ("python-async-await-patterns", ("python", "asyncio", "taskgroup"),
     ("async", "taskgroup", "asyncio", "cancellation", "timeout", "queue", "structured concurrency")),
    ("typescript-strictness-migration", ("typescript", "tsc"),
     ("conditional types", "mapped types", "discriminated union", "public types", "type compatibility",
      "declaration", "declarations", "strictness", "strict mode", "generic inference", "typed events", "noinfer")),
    ("test-driven-development", ("flaky", "flakiness", "async", "concurrent"),
     ("regression", "tests", "test", "flake", "fake timers")),
    ("database-engineer-agent", ("postgresql", "postgres", "sqlstate"),
     ("serializable", "40001", "write skew", "serialization failure", "idempotency", "transaction isolation")),
    ("language-specialist-agent", ("kotlin", "jvm", "kotlinx.coroutines"),
     ("coroutine", "cancellation", "structured concurrency", "virtual time", "thread dump", "jfr")),
    ("language-specialist-agent", ("c++", "c/c++", "clang", "cpp", "c memory", "c sanitizer"),
     ("memory safety", "ownership", "undefined behavior", "sanitizer", "asan", "ubsan", "lifetime")),
    ("property-based-testing", ("property-based", "property based", "stateful property", "fuzzing", "fuzz test"),
     ("fuzz", "property", "corpus", "generator", "shrink", "invariant")),
)

RUSSIAN_ENGINEERING_RULES = (
    ("staff-debugger-agent",
     ("golang", "go", "горутин", "rust", "tokio", "node", "typescript", "javascript"),
     ("асинхрон", "жизненный цикл задач", "жизненного цикла задач", "отмена контекста",
      "отмена задач", "отмена запроса", "гонк", "гонок", "взаимоблокиров", "дедлок",
      "утечк горутин", "утечка горутин", "утечки горутин", "обёртыван", "обертыван",
      "оборачиван", "цепочк ошибок", "владен", "безопасность памяти", "потоков")),
    ("python-async-await-patterns", ("python", "питон", "asyncio", "taskgroup"),
     ("асинхрон", "отмен", "жизненн", "утечк задач", "очеред", "таймаут")),
    ("typescript-strictness-migration", ("typescript", "тайпскрипт", "tsc"),
     ("совместимост типов", "совместимость типов", "совместимости типов", "вывод типов",
      "деклараци", "условн тип", "условные тип", "дискриминируем")),
    ("language-specialist-agent", ("kotlin", "котлин", "jvm", "c++", "c/c++", "clang"),
     ("корутин", "сопрограм", "отмен", "утечк", "владен", "безопасност памят",
      "безопасность памяти", "неопределённ", "неопределенн", "санитайзер", "дамп поток")),
    ("database-engineer-agent", ("postgresql", "postgres", "постгрес", "sqlstate"),
     ("изоляци", "сериализац", "идемпотент", "аномали транзакц")),
    ("test-driven-development", ("регрессион", "регрессия", "регрессий"),
     ("тест", "провер", "воспроизвед")),
    ("property-based-testing", ("фаззинг", "фазз-тест", "фаззинг-тест", "тестирование на основе свойств",
                                "тестирование свойств", "тесты на свойства", "генеративное тестирование"),
     ("фазз", "фаззинг", "свойств", "генератив", "инвариант", "корпус")),
)


# Independently match technology, operation and/or symptom concepts. A trailing
# asterisk denotes an intentional word-prefix match (plural/inflected forms).
# Plain terms, unlike legacy substring aliases, match complete tokens.
def concept_groups_match(brief: str, groups: tuple[tuple[str, ...], ...]) -> bool:
    words = re.findall(r"[^\W_]+", brief.casefold())
    def match(term: str) -> bool:
        parts = re.findall(r"[^\W_]+\*?", term.casefold())
        if not parts:
            return False
        return any(all(word.startswith(part[:-1]) if part.endswith("*") else word == part
                       for word, part in zip(words[i:i + len(parts)], parts))
                   for i in range(len(words) - len(parts) + 1))
    return all(any(match(term) for term in group) for group in groups)


def test_writing_intent(brief: str) -> bool:
    # The test or coverage must be the object of the writing action, not an
    # unrelated mention (e.g. creating a report using existing test output).
    return bool(re.search(
        r"\b(?:write|add|create|start with)\s+"
        r"(?:(?:a|an|the|new|another|additional|focused|missing|minimal|targeted|failing|unit|regression)\s+){0,4}"
        r"(?:tests?|regression coverage)\b(?!\s+(?:report|output|results?|plans?|summary)\b)"
        r"|\b(?:напиш\w*|добав\w*|созда\w*|покрой)\s+"
        r"(?:(?:нов\w*|регрессион\w*|юнит[ -]?|модульн\w*|падающ\w*)\s*){0,3}"
        r"(?:тест\w*|покрыт\w*)\b",
        brief,
    ))


def ordinary_documentation_intent(brief: str) -> bool:
    # Narrow explicit documentation tasks, not just a README mention.
    if not re.search(r"\b(?:readme|documentation|docs|документац\w*)\b", brief):
        return False
    if not re.search(
            r"^\s*(?:document|explain|describe|документир\w*|опиши|объясни)\b"
            r"|^\s*(?:write|create|draft|prepare|update|add|напиш\w*|созда\w*|обнов\w*)\s+"
            r"(?:(?:a|an|the|product|technical|developer|user|new|техническ\w*|пользовательск\w*)\s+){0,4}"
            r"(?:readme|documentation|docs|документац\w*)\b", brief):
        return False
    # Separate implementation commands preserve mixed requests.
    return not re.search(
        r"(?:\band\b|\bthen\b|[.;]|\bи\b|\bзатем\b)\s+"
        r"(?:fix|implement|build|add|create|write|test|refactor|migrate|enable|исправ\w*|реализ\w*|добав\w*|напиш\w*|провер\w*)\b",
        brief,
    )


# Distinct evidence groups constrain specificity; do not broaden ungrounded
# kernel fallback or infer implementation intent from an isolated framework.
ORDINARY_SPECIALIST_CONCEPTS = (
    ("java-spring-integration", (
        ("spring ai", "spring boot"),
        ("spring ai", "chatclient", "chatmodel", "advisor*", "llm", "language model", "языков* модел*"),
        ("connect*", "configur*", "fix*", "test*", "verify", "review*", "timeout", "check*", "разбер*", "настро*", "провер*", "исправ*"),
    )),
    ("java-spring-integration", (
        ("spring jdbc", "spring boot", "jdbcclient", "jdbctemplate"),
        ("jdbc", "jdbcclient", "jdbctemplate", "transaction*", "rollback", "datasource", "транзакц*", "откат*"),
        ("fix*", "review*", "test*", "verify", "check*", "debug*", "prevent*", "реализ*", "провер*", "исправ*", "найди"),
    )),
    ("java-spring-integration", (
        ("maven", "mvn", "mvnw", "surefire", "failsafe"),
        ("junit", "surefire", "failsafe", "maven verify", "mvn verify", "mvn test", "test report*", "integration test*", "тестов* отчёт*", "отчёт* тест*", "интеграцион* тест*"),
        ("test*", "verif*", "review*", "fix*", "missing", "skip*", "проверь", "провер*", "найд*", "пропуст*", "пропущ*", "свер*", "исправ*"),
    )),
    ("java-spring-integration", (
        ("flyway",),
        ("migration*", "schema", "checksum", "validate", "upgrade", "history", "миграц*", "схем*", "обновлен*", "истори*"),
        ("review*", "verify", "validate", "fix*", "test*", "migrate*", "провер*", "исправ*", "обнов*", "мигрир*"),
    )),
    ("java-spring-integration", (
        ("testcontainers",), ("java", "spring", "junit", "maven"),
        ("postgres", "postgresql", "database", "постгрес*", "баз* данных"),
        ("test*", "verify", "fix*", "review*", "провер*", "тест*", "исправ*"),
    )),
    ("database-schema-migration-auditor", (
        ("flyway",), ("migration*", "schema", "table*", "history", "checksum", "миграц*", "схем*", "таблиц*", "истори*"),
        ("review*", "verify", "validate", "test*", "fix*", "провер*", "исправ*", "обнов*"),
    )),
    ("data-import-export-pipeline", (
        ("csv", "xlsx", "spreadsheet*", "json", "таблиц*"),
        ("import*", "export*", "convert*", "parse*", "ingest*", "normalize*", "импорт*", "экспорт*", "преобраз*", "загруз*", "конверт*"),
        ("row*", "record*", "column*", "spreadsheet*", "csv", "xlsx", "input schema", "строк*", "запис*", "столбц*"),
    )),
    ("react-composition-contracts", (
        ("react",),
        ("prop*", "variant*", "component api", "controlled state", "контролируем* состояни*", "пропс*", "вариант*"),
        ("compos*", "refactor*", "boolean*", "shared state", "simplif*", "рефактор*", "булев*", "композици*", "упрост*"),
    )),
    ("react-aria-advanced-interactions", (
        ("react", "react aria"),
        ("combobox*", "autocomplete*", "listbox*", "dropdown*", "select input", "комбобокс*", "автодополн*", "выпадающ* спис*"),
        ("keyboard*", "focus*", "ime", "composition*", "screen reader", "aria", "клавиатур*", "фокус*", "композици*"),
    )),
    ("react-performance-investigation", (
        ("react", "next.js", "nextjs"),
        ("render*", "rerender*", "re render*", "profiler*", "bundle*", "waterfall*", "рендер*", "профилиров*", "бандл*"),
        ("slow*", "unnecessary", "excessive", "avoid*", "reduc*", "measure*", "profil*", "latency", "медлен*", "лишн*", "избыточ*", "замер*", "сниз*"),
    )),
    ("react-server-client-boundary-audit", (
        ("react", "next.js", "nextjs", "rsc"),
        ("server component*", "client component*", "серверн* компонент*", "клиентск* компонент*"),
        ("serializ*", "hydration", "use client", "boundary", "nonserializ*", "сериализац*", "гидратац*", "границ*"),
    )),
    ("webgl-resource-lifecycle", (
        ("three.js", "threejs", "webgl", "r3f", "react three fiber"),
        ("texture*", "geometr*", "material*", "renderer*", "gpu", "render target*", "asset*", "текстур*", "геометр*", "материал*", "ресурс*"),
        ("leak*", "dispos*", "retain*", "cleanup", "teardown", "unmount*", "context loss", "утеч*", "освобожд*", "очист*", "размонтирован*"),
    )),
    ("threejs-scene-architecture", (
        ("three.js", "threejs", "webgl"),
        ("scene*", "camera*", "renderer*", "lighting", "сцен*", "камер*", "освещен*"),
        ("architect*", "design*", "setup", "initialize*", "resize*", "structure*", "созда*", "спроектир*", "настро*", "размер*"),
    )),
    ("r3f-scene-pattern-library", (
        ("r3f", "react three fiber", "drei"),
        ("scene*", "camera*", "controls", "lighting", "loader*", "asset*", "сцен*", "камер*", "освещен*", "загрузчик*"),
        ("implement*", "build*", "design*", "suspense", "demand", "state", "созда*", "реализ*", "настро*", "состояни*"),
    )),
    ("react-three-fiber-components", (
        ("r3f", "react three fiber"),
        ("component*", "hook*", "useframe", "компонент*", "хук*"),
        ("suspense", "animate*", "state", "render*", "анимац*", "состояни*", "рендер*"),
    )),
    ("database-schema-migration-auditor", (
        ("postgres", "postgresql", "database", "sql", "постгрес*", "база данных", "базе данных"),
        ("schema", "table*", "column*", "migration*", "схем*", "таблиц*", "колонк*", "столбц*", "миграц*"),
        ("backfill*", "rolling", "zero downtime", "expand contract", "dual write*", "backward compatible", "совместим*", "бэкфилл*", "без простоя"),
    )),
    ("postgres-lock-budget-migrations", (
        ("postgres", "postgresql", "постгрес*"),
        ("migration*", "ddl", "index*", "alter table", "миграц*", "индекс*"),
        ("lock*", "concurrent*", "blocking", "timeout*", "блокиров*", "таймаут*"),
    )),
    ("alembic-migration-workflows", (
        ("alembic",),
        ("revision*", "head*", "autogenerate", "upgrade*", "downgrade*", "миграц*", "ревизи*"),
    )),
    ("typescript-strictness-migration", (
        ("typescript", "tsc", "tsconfig", "тайпскрипт*"),
        ("strict*", "noimplicitany", "strictnullchecks", "nullable", "nullability", "строг* типизац*"),
        ("migrat*", "enable*", "fix*", "adopt*", "convert*", "мигрир*", "включ*", "исправ*"),
    )),
    ("code-simplification", (
        ("refactor*", "simplif*", "рефактор*", "упрост*"),
        ("duplicate*", "redundan*", "dead code", "nested condition*", "лишн* услов*", "дублиру*", "дублирован*", "вложенн* услов*"),
        ("logic", "function*", "branch*", "condition*", "implementation", "код*", "функци*", "ветк*", "услов*"),
    )),
    ("refactoring-coach-agent", (
        ("refactor*", "extract*", "рефактор*", "выдел*"),
        ("characterization test*", "preserve behavior", "keep behavior", "without changing behavior", "same behavior", "характеризацион* тест*", "сохрани* поведени*", "без изменени* поведени*"),
    )),
    ("test-driven-development", (
        ("test*", "coverage", "тест*", "покрыт*"),
        ("unit", "regression*", "red green", "failing", "регрессион*", "юнит*", "падающ*"),
        ("write", "add", "create", "cover*", "start", "напиш*", "добав*", "созда*", "покрой*"),
    )),
)


def apply_direct_skill_aliases(enriched: list[dict], skill_index: list[dict], brief_haystack: str) -> None:
    if not enriched:
        return
    skills_by_name = {str(skill.get("name", "")): skill for skill in skill_index}
    target = enriched[0].setdefault("mapped_skills", [])
    direct: list[dict] = []
    direct_names: set[str] = set()
    candidates = [(name, any(contains_term(brief_haystack, term) for term in terms))
                  for name, terms in (*DIRECT_SKILL_ALIASES, *PRINCIPAL_BRIEF_ALIASES)]
    candidates.extend(
        (name, all(any(contains_term(brief_haystack, term) for term in terms)
                   for terms in (languages, risks)))
        for name, languages, risks in (*ENGINEERING_LANGUAGE_RULES, *RUSSIAN_ENGINEERING_RULES)
    )
    structured_data_workflow = all(any(contains_term(brief_haystack, term) for term in terms) for terms in (
        ("csv", "xlsx", "json"), ("import", "export", "импорт", "экспорт"),
        ("preview", "invalid row", "duplicate record", "validation", "audit trail", "audit log",
         "предпросмотр", "предварительн", "невалидн", "дубл", "валидац", "журнал аудита"),
    ))
    candidates.append(("data-import-export-pipeline", structured_data_workflow))
    # Match an explicit engineering task, not a tool name in isolation.
    ordinary_code_workflows = (
        ("node-package-release-engineering", (
            ("npm",), ("package release", "package exports", "tarball", "релиз пакета", "релиз npm пакета", "релиз npm-пакета", "экспорт пакета", "архив пакета"),
            ("exports", "build", "pack artifact", "tarball", "entrypoint", "сборк", "экспорт", "архив"),
        )),
        ("database-engineer-agent", (
            ("postgresql", "postgres", "постгрес"), ("duplicate insert", "duplicate record", "unique constraint", "дублирующ", "повторн вставк", "уникальн"),
            ("concurrent", "two workers", "parallel", "simultaneous", "одновременн", "параллельн", "два воркера"),
        )),
        ("test-driven-development", (
            ("regression test", "регрессионн"),
            ("fail before", "fails before", "failing before", "red-green", "до исправлен", "сначала пада"),
        )),
        ("python-dataclasses-pydantic-validation", (
            ("pydantic",), ("field validation", "field validator", "serialize", "serialization", "валидац пол", "валидатор пол", "сериализац"),
            ("add", "fix", "implement", "validate", "добав", "исправ", "реализ", "проверь"),
        )),
        ("code-simplification", (
            ("typescript", "тайпскрипт"), ("refactor", "рефактор"),
            ("redundant condition", "redundant branch", "duplicate condition", "simplify condition", "лишние услов", "лишних услов", "дублирующ"),
        )),
    )
    holdout_code_workflows = (
        ("test-driven-development", (
            ("regression", "регрессионн"), ("test", "coverage", "тест", "покрыт"),
            ("write", "add", "create", "cover", "напиш", "добав", "созда", "покрой"),
        )),
        ("data-import-export-pipeline", (
            ("csv", "xlsx"), ("json",), ("transform", "convert", "map rows", "преобраз", "конверт"),
        )),
        ("webgl-resource-lifecycle", (
            ("three.js", "threejs", "webgl"), ("material", "render target", "image bitmap", "материал"),
            ("leak", "dispose", "release resources", "unmount", "утеч", "освобожд", "размонтирован"),
        )),
        ("react-aria-advanced-interactions", (
            ("react",), ("combobox", "text input", "комбобокс", "поле ввода"),
            ("ime", "composition event", "compositionstart", "compositionend", "события композиции"),
        )),
        ("python-packaging-pyproject-poetry-uv", (
            ("python", "питон"), ("source distribution", "sdist", "исходный дистрибутив", "исходного дистрибутив", "архив исходников"),
            ("wheel", "package data", "пакетные данн"), ("build", "rebuild", "verify", "prove", "сборк", "собер", "провер"),
        )),
        ("pytest-fixtures-and-parametrization", (
            ("python fixture", "pytest fixture", "фикстур python", "фикстур pytest"),
            ("setup", "инициализац", "подготовк"), ("cleanup", "teardown", "освобожд", "очистк"),
            ("fail", "error", "сбой", "ошибк"),
        )),
        ("localization-i18n-engineering", (
            ("local time", "local date", "локальное врем", "локальн дат"),
            ("dst", "daylight saving", "ambiguous", "nonexistent", "зимнее врем", "летнее врем", "неоднозначн", "несуществующ"),
            ("check", "test", "verify", "date entry", "form", "провер", "форм"),
        )),
        ("storybook-interaction-tests", (
            ("storybook", "checkbox story", "story with checkbox", "истори checkbox", "истори чекбокс"),
            ("checkbox", "check state", "checked state", "чекбокс"),
            ("controlled", "checked state", "управляем", "состояни"), ("test", "click", "провер", "тест", "клик"),
        )),
        ("monorepo-boundary-architecture", (
            ("monorepo", "монорепозитор"),
            ("dependency graph", "impacted package", "affected package", "package export", "граф зависим", "затронутые пакет", "экспортн"),
            ("build", "test", "check", "verify", "сборк", "собер", "тест", "провер"),
        )),
        ("cross-language-test-gate", (
            ("python", "питон"), ("typescript", "тайпскрипт"),
            ("json values", "json value", "json значени", "значени json"),
            ("test vector", "shared vector", "тестовые вектор", "тестов вектор"), ("compare", "test", "сравн", "тест"),
        )),
        ("mutation-testing-strategy", (
            ("mutation testing", "мутационное тестирован", "мутационного тестирован"),
            ("threshold", "numeric boundary", "boundary", "порог", "граничн"), ("run", "test", "запуст", "провер", "тест"),
        )),
    )
    # Explicit documentation-only instructions should not trigger these new
    # implementation-oriented rules. Existing aliases and routed packs are unchanged.
    documentation_only = all(any(contains_term(brief_haystack, term) for term in group) for group in (
        ("readme", "documentation", "docs", "документац"),
        ("no implementation change", "without changing implementation", "no code change",
         "without changing code", "не меняй код", "без изменений кода", "без изменения кода"),
    ))
    candidates.extend((name, not documentation_only and all(any(contains_term(brief_haystack, term) for term in group)
                                 for group in groups)) for name, groups in ordinary_code_workflows)
    prose_only = any(contains_term(brief_haystack, term) for term in ("only edit prose", "edit prose only", "только отредактируй текст", "только правка текста"))
    docs_context = any(contains_term(brief_haystack, term) for term in ("readme", "documentation", "docs", "документац"))
    holdout_docs_only = documentation_only or prose_only or (docs_context and contains_term(brief_haystack, "without code changes"))
    copyedit_only = docs_context and any(contains_term(brief_haystack, term) for term in ("typo", "spelling", "опечат")) and not any(
        contains_term(brief_haystack, term) for term in ("and build", "and test", "and add", "and implement", "и собер", "и добав", "и реализ", "и провер"))
    docs_intent = ordinary_documentation_intent(brief_haystack)
    writes_tests = test_writing_intent(brief_haystack)
    # Pyright is also supported by the Python typing skill. Only match an explicit
    # checker command at the start of the brief, not quoted or later prose.
    pyright_request = re.match(
        r"\s*(?:please\s+|пожалуйста,?\s+)?"
        r"(?:run|configure|enable|fix|resolve|address|запусти|настрой|включи|исправь|устрани)\s+"
        r"(?:(?:the|strict|errors?|diagnostics?|type|typing|checking|with|using|reported|by|"
        r"ошибк\w*|строг\w*|типизац\w*|через)\s+){0,6}"
        r"pyright\b(?!(?:['’]s)?\s+(?:version|release|package|lockfile|docs|documentation|readme|"
        r"manual|tutorial|guide|example|note|notes|верси\w*|документац\w*)\b)",
        brief_haystack,
    )
    candidates.append(("python-typing-and-mypy-strictness", bool(pyright_request)
                       and not (holdout_docs_only or copyedit_only or docs_intent)))
    candidates.extend((name, not (holdout_docs_only or copyedit_only or docs_intent)
                       and (name != "test-driven-development" or writes_tests)
                       and all(any(contains_term(brief_haystack, term) for term in group)
                               for group in groups)) for name, groups in holdout_code_workflows)
    specialist_matches = [(name, concept_groups_match(brief_haystack, groups)
                           and (name != "test-driven-development" or writes_tests))
                          for name, groups in ORDINARY_SPECIALIST_CONCEPTS]
    candidates.extend((name, not (holdout_docs_only or copyedit_only or docs_intent) and matched)
                      for name, matched in specialist_matches)
    if docs_intent and any(matched for _, matched in specialist_matches):
        candidates.append(("technical-writer-agent", True))
    ordinary_documentation = holdout_docs_only and (
        prose_only or re.search(r"\bdocument\b", brief_haystack) or contains_term(brief_haystack, "документир")) and any(
        contains_term(brief_haystack, term) for term in ("source distribution", "sdist", "pytest fixture", "storybook", "monorepo", "dst", "timezone", "монорепозитор", "часов пояс", "зимнее врем"))
    candidates.append(("technical-writer-agent", bool(ordinary_documentation)))
    ordinary_workflows = (
        ("technical-writer-agent", (
            ("readme",), ("runnable example", "usage example", "пример использования", "примеры использования", "исполняемый пример", "исполняемого примера"),
            ("add", "update", "write", "document", "добав", "обнов", "напиш", "опиши"),
        )),
        ("technical-writer-agent", (
            ("rest api", "rest-api", "api response", "api contract", "rest эндпоинт", "ответы api", "контракт api"),
            ("response example", "error contract", "error response", "пример ответ", "примеры ответ", "контракт ошиб", "ответы с ошибк"),
            ("document", "write docs", "write documentation", "update docs", "документир", "опиши"),
        )),
        ("api-interface-design", (
            ("webhook", "вебхук"), ("payload", "данные", "данных", "событие"),
            ("invalid", "malformed", "reject", "validate", "невалидн", "некорректн", "отклон", "провер"),
        )),
        ("release-notes-changelog-automation", (
            ("release note", "заметки к релизу", "заметки о релизе", "заметок к релизу"),
            ("write", "prepare", "generate", "update", "draft", "подготов", "состав", "напиш", "обнов"),
        )),
        ("api-interface-design", (
            ("rest api", "rest-api", "rest endpoint", "http api", "rest эндпоинт"),
            ("cursor", "курсорн"), ("pagination", "paging", "пагинац"),
            ("implement", "add", "design", "добав", "реализ", "спроектируй"),
        )),
        ("api-contract-test-generator", (
            ("openapi",), ("schema", "response types", "схем", "тип ответ", "типы ответ"),
            ("validate", "check", "test", "verification", "проверь", "провер", "валидац"),
        )),
        ("webgl-resource-lifecycle", (
            ("three.js", "threejs", "webgl"), ("texture", "gpu resource", "geometry", "текстур", "геометр", "gpu"),
            ("leak", "dispose", "unmount", "switching models", "switch models", "утеч", "освобожд", "размонтирован", "смене моделей"),
        )),
        ("gltf-validation-release-gate", (
            ("gltf", "glb"), ("asset", "texture", "file size", "missing", "текстур", "размер файла", "ресурс"),
            ("validate", "validation", "check", "провер", "валидац"),
        )),
    )
    candidates.extend((name, all(any(contains_term(brief_haystack, term) for term in group)
                                 for group in groups)) for name, groups in ordinary_workflows)
    # A platform name alone is not a request for conversion analysis.
    matches = {name for name, matched in candidates if matched}
    # Legacy test aliases are also subject to explicit documentation-only intent.
    # Preserve mixed requests and existing test-fix aliases, but do not infer a
    # request for new tests from examples or already-available test results.
    if "test-driven-development" in matches:
        negative_test_action = re.compile(
            r"\b(?:do not|don['’]t)\s+(?:add|write|create)\s+"
            r"(?:(?:a|an|the|any|new|another|additional|focused|missing|minimal|targeted|failing|unit|regression)\s+){0,4}(?:tests?|regression coverage)\b"
            r"|\bне\s+(?:добавляй|пиши|создавай)\s+"
            r"(?:(?:нов\w*|регрессион\w*|модульн\w*)\s+){0,3}тест\w*\b"
        )
        explicit_no_tests = bool(negative_test_action.search(brief_haystack))
        affirmative_text = negative_test_action.sub("", brief_haystack)
        positive_test_action = test_writing_intent(affirmative_text)
        # Be conservative about mixed briefs: a second engineering command is
        # independent of the documentation task, even if it refers to a test as
        # "its assertion" rather than repeating the word test.
        independent_action = bool(re.search(
            r"(?:\b(?:and|then|also|as well as|along with|plus|but|и|затем|также)\b|[,.;])\s+"
            r"(?:also\s+)?(?:fix(?:ing)?|implement|build|add|create|write|test|refactor|migrate|enable|"
            r"исправ\w*|реализ\w*|добав\w*|напиш\w*|провер\w*|созда\w*)\b",
            affirmative_text,
        ))
        non_test_docs = ((docs_intent or holdout_docs_only or copyedit_only)
                         and not independent_action and not positive_test_action)
        if non_test_docs or (explicit_no_tests and not positive_test_action and not independent_action and
                             (docs_context or "release-notes-changelog-automation" in matches)):
            matches.discard("test-driven-development")
            if non_test_docs and not matches & {"docs-information-architect-agent", "technical-writer-agent"}:
                candidates.append(("technical-writer-agent", True))
                matches.add("technical-writer-agent")
    # A README spelling correction is not a request to validate or implement a workflow.
    if "docs-information-architect-agent" in matches and any(
            contains_term(brief_haystack, term) for term in ("typo", "spelling", "опечат")):
        if not any(contains_term(brief_haystack, term) for term in (
                "validate gltf", "validate the gltf", "check gltf", "проверь gltf", "проверить gltf",
                "validate glb", "check glb", "проверь glb")):
            matches.discard("gltf-validation-release-gate")
        if not any(contains_term(brief_haystack, term) for term in (
                "fix texture leak", "fix gpu resource leak", "dispose texture", "освободи текстур", "устрани утеч")):
            matches.discard("webgl-resource-lifecycle")
        # Match the verb implement, not the noun in "no implementation change".
        webhook_action = re.search(r"\bimplement\b", brief_haystack) or any(
            contains_term(brief_haystack, term) for term in (
                "build webhook", "fix webhook receiver", "validate webhook", "reject invalid webhook",
                "handle webhook", "реализ", "добавь обработчик", "отклон", "обработай", "исправь обработчик"))
        if any(contains_term(brief_haystack, term) for term in ("webhook", "вебхук")) and not webhook_action:
            matches.discard("api-interface-design")
            matches.discard("background-jobs-queues")
    if not structured_data_workflow and any(contains_term(brief_haystack, term) for term in ("csv module", "модуль csv")):
        matches.discard("data-import-export-pipeline")
    if "docs-information-architect-agent" in matches and re.search(
            r"\b(?:no|without)\s+(?:a\s+)?ci(?:\s+(?:failure|error))?\b|\bбез\s+ошибок\s+ci\b",
            brief_haystack):
        matches.discard("ci-failure-triage")
    if brief_haystack.strip(" .?!") in {"read data", "change settings", "прочитай данные", "измени настройки"}:
        candidates.append(("requirements-analyst-agent", True))
        matches.add("requirements-analyst-agent")
    if "mcp-security-review" in matches and not any(
            word in brief_haystack for word in ("build", "create", "implement", "созда", "реализ")):
        matches.discard("mcp-integration-builder")
    if matches & {"google-ads-mcp-reporting", "ppc-budget-bid-optimizer", "google-ads-account-audit"}:
        if not any(term in brief_haystack for term in ("conversion", "конверс", "pmax", "performance max")):
            matches.discard("google-ads-conversion-quality")
    if "telegram-bot-api-reliability" in matches and not any(
            term in brief_haystack for term in ("architecture", "архитектур")):
        matches.discard("telegram-bot-solution-architecture")
    # Keep a provider-specific delivery task specialized unless the task also names a queue.
    if "telegram-bot-api-reliability" in matches and not any(
            contains_term(brief_haystack, term) for term in ("queue", "worker", "background job", "очеред", "воркер")):
        matches.discard("background-jobs-queues")
    if "mcp-integration-builder" in matches:
        matches.add("mcp-security-review")
    for skill_name, _ in candidates:
        if skill_name in direct_names:
            continue
        if skill_name not in matches:
            continue
        skill = skills_by_name.get(skill_name)
        if not skill:
            continue
        direct.append(
            {
                "score": 99,
                "name": skill_name,
                "path": skill.get("path", ""),
                "description": skill.get("description", ""),
                "reason": "direct-brief-alias",
            },
        )
        direct_names.add(skill_name)

    if direct:
        target[:] = direct + [skill for skill in target if skill.get("name", "") not in direct_names]


def enrich_selected(
    selected: list[tuple[float, dict]],
    skill_index: list[dict],
    brief_haystack: str,
    budget: str,
) -> list[dict]:
    enriched = []
    for score, record in selected:
        item = dict(record)
        item["score"] = round(score, 2)
        item["estimated_context_cost"] = round(estimate_context_cost(record, budget), 2)
        item["estimated_roi"] = round(estimate_roi(score, record, budget, False), 2)
        item["mapped_skills"] = map_existing_skills(record, skill_index)
        item["direct_skill_matches"] = []
        enriched.append(item)
    apply_direct_skill_aliases(enriched, skill_index, brief_haystack)
    for item in enriched:
        item["direct_skill_matches"] = [
            skill["name"]
            for skill in item.get("mapped_skills", [])
            if skill.get("reason") == "direct-brief-alias"
        ]
    return enriched


def render_markdown(selected: list[dict], project: Path, budget: str, brief: str, ext_counts: Counter[str], intent_domains: set[str]) -> str:
    lines = [
        "# Quality/Cost Capability Selection",
        "",
        f"Project: `{project}`",
        f"Budget: `{budget}`",
        f"Brief: {brief or '(not provided)'}",
        "",
        "## Selected",
        "",
        "| Score | ROI | Cost | Group | Kind | Capability | Existing skill |",
        "|---:|---:|---:|---:|---|---|---|",
    ]
    for record in selected:
        mapped = record.get("mapped_skills", [])
        skill_name = f"`{mapped[0]['name']}`" if mapped else "-"
        lines.append(
            f"| {record['score']:.1f} | {record['estimated_roi']:.1f} | {record['estimated_context_cost']:.2f} | {record['group']} {record['group_label']} | {record['kind']} | `{record['id']}` | {skill_name} |"
        )

    read_paths: list[str] = []
    seen_paths: set[str] = set()
    def add_read_path(skill: dict) -> None:
        path = skill.get("path", "")
        if path and path not in seen_paths:
            read_paths.append(path)
            seen_paths.add(path)

    # Explicit aliases are consolidated into the first mapped record. Preserve
    # every direct match before filling the remaining read budget with context.
    for record in selected:
        for skill in record.get("mapped_skills", []):
            if skill.get("reason") == "direct-brief-alias":
                add_read_path(skill)
    for record in selected:
        for skill in record.get("mapped_skills", [])[:1]:
            add_read_path(skill)

    lines.extend(
        [
            "",
            "## Read Next",
            "",
            "Open only these mapped `SKILL.md` files when they are relevant to the task. Do not open the full 4500-record catalog.",
        ]
    )
    if read_paths:
        for path in read_paths[:12]:
            lines.append(f"- `{Path(path) / 'SKILL.md'}`")
        if len(read_paths) > 12:
            lines.append(f"- {len(read_paths) - 12} additional mapped path(s) omitted by the 12-path read limit.")
    else:
        lines.append("- No direct installed skill mapping; use the selected capability ids as routing hints.")

    direct_matches = []
    seen_direct: set[str] = set()
    for record in selected:
        for skill_name in record.get("direct_skill_matches", []):
            if skill_name not in seen_direct:
                direct_matches.append(skill_name)
                seen_direct.add(skill_name)
    if direct_matches:
        lines.extend(
            [
                "",
                "## Direct Skill Matches",
                "",
                "These skills matched explicit terms in the task brief and are surfaced even when several aliases trigger at once.",
            ]
        )
        for skill_name in direct_matches:
            lines.append(f"- `{skill_name}`")

    lines.extend(
        [
            "",
            "## Use Order",
            "",
            "1. Keep the legacy selector principle: Group quotas, non-overlap, and compact mapped `SKILL.md` reads still win.",
            "2. Run Group 1 records first and keep their output compact.",
            "3. Add Group 2 records only where they affect implementation or validation.",
            "4. Use Group 3 records only when risk, value, or explicit TURBO justifies deeper context.",
            "5. Prefer higher ROI when two capabilities solve the same failure mode.",
            "",
            "## Intent Domains",
            "",
        ]
    )
    if intent_domains:
        for domain in sorted(intent_domains):
            lines.append(f"- `{domain}`")
    else:
        lines.append("- No explicit brief intent domain detected; selector used project evidence and fallback support domains.")
    lines.extend(
        [
            "",
            "## File Signal Summary",
            "",
        ]
    )
    for ext, count in ext_counts.most_common(12):
        lines.append(f"- `{ext}`: {count}")
    if not ext_counts:
        lines.append("- No files scanned.")
    return "\n".join(lines) + "\n"


def render_ids(selected: list[dict]) -> str:
    lines = ["# Capability IDs", ""]
    for record in selected:
        mapped = record.get("mapped_skills", [])
        if mapped:
            skill_names = []
            seen_names: set[str] = set()
            for skill in mapped[:3]:
                name = str(skill.get("name", ""))
                if name and name not in seen_names:
                    skill_names.append(name)
                    seen_names.add(name)
            suffix = " -> " + ", ".join(skill_names)
        else:
            suffix = ""
        lines.append(f"- {record['id']} [{record['group_label']}]{suffix}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    default_root = Path(__file__).resolve().parents[1]
    parser.add_argument("--catalog", default=str(default_root / "references" / "core-3000-capabilities.json"))
    parser.add_argument("--skill-index", default=None)
    parser.add_argument("--skills-root", default=None)
    parser.add_argument("--project", default=".")
    parser.add_argument("--brief", default="")
    parser.add_argument("--budget", choices=["lean", "balanced", "deep", "turbo"], default="balanced")
    parser.add_argument("--max", type=int, default=24)
    parser.add_argument("--json-output", default="")
    parser.add_argument("--format", choices=["compact", "ids"], default="compact")
    parser.add_argument("--project-scan", choices=["auto", "full", "off"], default="auto")
    args = parser.parse_args()
    if args.max < 1:
        parser.error("--max must be positive")
    if args.project_scan != "off" and (not args.project.strip() or not Path(args.project).is_dir()):
        parser.error(f"project directory does not exist: {args.project}")
    if args.skills_root is not None and not args.skills_root.strip():
        parser.error("--skills-root must not be empty")

    catalog_path = Path(args.catalog)
    # In a checkout, resolve its own metadata before any separate CODEX_HOME.
    # An explicit --skill-index remains authoritative when no skills root was supplied.
    local_index = default_root.parent.parent / "skill-index.json"
    skill_index_path = Path(args.skill_index) if args.skill_index else local_index
    catalog = load_json(catalog_path)
    skills_root = Path(args.skills_root) if args.skills_root is not None else None
    if skills_root is None and not skill_index_path.exists():
        if args.skill_index is None:
            skills_root = default_root.parent
        else:
            parser.error(f"skill index not found: {skill_index_path}")
    try:
        skill_index = load_skill_index(skill_index_path, skills_root)
    except ValueError as exc:
        parser.error(str(exc))
    skill_names = {str(skill.get("name", "")) for skill in skill_index}
    for skill_name, _ in (*DIRECT_SKILL_ALIASES, *PRINCIPAL_BRIEF_ALIASES):
        if skill_name not in skill_names:
            close = difflib.get_close_matches(skill_name, skill_names, n=3)
            print(
                f"warning: direct skill alias '{skill_name}' is not present in the skill index"
                + (f"; closest={', '.join(close)}" if close else ""),
                file=os.sys.stderr,
            )

    project = Path(args.project).resolve()
    max_files, read_snippets = project_scan_settings(args.project_scan)
    if max_files > 0:
        file_names, ext_counts, snippets = walk_project(project, max_files=max_files, read_snippets=read_snippets)
    else:
        file_names, ext_counts, snippets = [], Counter(), ""
    brief_haystack = normalize(args.brief)
    project_haystack = normalize("\n".join(file_names) + "\n" + snippets)
    haystack = normalize(args.brief + "\n" + "\n".join(file_names) + "\n" + snippets)
    intent_domains = infer_intent_domains(brief_haystack)
    selected = enrich_selected(
        select_records(catalog, brief_haystack, project_haystack, file_names, args.budget, args.max),
        skill_index,
        brief_haystack,
        args.budget,
    )

    if args.json_output:
        Path(args.json_output).write_text(json.dumps(selected, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.format == "ids":
        print(render_ids(selected))
    else:
        print(render_markdown(selected, project, args.budget, args.brief, ext_counts, intent_domains))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
