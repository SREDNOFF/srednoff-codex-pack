---
name: java-spring-integration
description: Use for relevant Java or Spring services when investigating Maven/Surefire/Failsafe execution, Spring JDBC transaction boundaries, Flyway upgrades, PostgreSQL Testcontainers, or Spring AI ChatClient integration.
---

# Java Spring Integration

Identify the changed service/module, exact revision, repository build convention, Java toolchain/release, resolved stack versions and active profile. Keep the existing stack; use a local, explicitly authorized fixture. Do not equate discovered tooling, configuration, successful compilation or a green neighboring test with observed behavior.

Open only the focused reference(s) justified by the task and files:

- Maven lifecycle, reports or CI diagnosis: [Maven verification](references/maven-verification.md).
- Spring-managed data writes or rollback: [JDBC transactions](references/spring-jdbc-transactions.md).
- Flyway schema history or upgrades: [Flyway upgrades](references/flyway-upgrades.md).
- Java integration tests that require actual PostgreSQL: [Testcontainers](references/testcontainers-postgresql.md).
- Spring AI provider, ChatClient, advisors, call/stream boundaries: [Spring AI integration](references/spring-ai-boundaries.md).

Use existing database-schema-migration-auditor, postgres-lock-budget-migrations, cross-language-test-gate, and production-review when their actual concerns apply; never duplicate generic release, lock or orchestration policy here.

Return exact command/fixture, evidence for the changed boundary, known limitations, and a distinct BLOCKED status when a required toolchain, container, integration or provider double is unavailable. Do not install tools, invoke live providers, change shared environments, or publish from this skill alone.
