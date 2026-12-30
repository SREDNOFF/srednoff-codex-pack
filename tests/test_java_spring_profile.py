"""Original JVM profile regression cases; no Java runtime/model quality claim."""
from pathlib import Path
import tempfile
import unittest

from scripts import skill_catalog as catalog

JVM = "java-spring-integration"
MIGRATION = "database-schema-migration-auditor"
NEW = {JVM}

# Authored independently before the candidate exists. Do not tune against this
# set and then call it unseen; freeze a fresh contrast set for acceptance.
CASES = (
    ("J01-en", "Connect a Spring AI ChatClient to a local model stub. Prove a provider timeout leaves the deterministic calculator result intact.", {JVM}, set()),
    ("J02-ru", "Разберись, почему Spring AI Advisor иначе ведёт себя при streaming. Проверь порядок вызовов call и stream с локальной заглушкой.", {JVM}, set()),
    ("J03-en", "Fix a Spring JDBC transaction that commits the first update when a checked exception escapes. Verify the rollback in a disposable database.", {JVM}, set()),
    ("J04-ru", "Проверь интеграционные тесты Spring JDBC с Testcontainers PostgreSQL: независимые подключения, конкурирующая запись и повтор операции.", {JVM}, set()),
    ("J05-en", "The Maven build succeeds but the Failsafe integration test never appears. Verify the expected JUnit class in fresh XML reports.", {JVM}, set()),
    ("J06-ru", "Найди причину, почему Maven Surefire пропустил конкретный JUnit тест и отчёт XML не подтверждает его выполнение.", {JVM}, set()),
    ("J07-en", "Review a Flyway versioned migration with a checksum mismatch. Preserve the applied migration and verify against PostgreSQL history.", {JVM, MIGRATION}, set()),
    ("J08-ru", "Проверь обновление заполненной PostgreSQL базы через Flyway: после миграции validate должен подтверждать неизменность истории.", {JVM, MIGRATION}, set()),
    ("J09-multi", "Fix rollback for a Spring JDBC write and verify the named Maven Failsafe integration test using the fresh report.", {JVM}, set()),
    ("N01-js", "Fix a JavaScript regression in a browser utility and write a focused failing unit test before the patch.", {"test-driven-development"}, NEW),
    ("N02-theme", "Design a spring-season campaign card for a landing page; choose typography and spacing.", set(), NEW),
    ("N03-docs", "Correct a typo in README about Spring AI Advisors and Maven Failsafe integration tests. Documentation only; do not change code or add tests.", set(), NEW),
    ("N04-android", "Fix a Kotlin Android Gradle dependency resolution error.", set(), NEW),
    ("N05-maven-deps", "List outdated Maven dependencies from the existing POM. Do not run or change tests.", set(), NEW),
    ("N06-sql", "Review a Python PostgreSQL migration for backward compatibility during rolling deploy; verify backfill behavior.", {MIGRATION}, NEW),
    ("N08-node-containers", "Write a Node.js Testcontainers PostgreSQL integration test using the existing TypeScript runner.", set(), NEW),
    ("N09-generic-java", "Summarize the product requirements for an application with a Java backend; no implementation work.", set(), NEW),
    ("N07-ru-docs", "Исправь опечатку в README про Spring JDBC и Testcontainers, только документация; код и тесты не изменяй.", set(), NEW),
)


SECOND_PASS_CASES = (
    ("L2-01-en", "Configure a second Spring AI ChatClient bean for staging. The local profile must use a stub and start without provider credentials. Verify the bean choice and timeout handling.", {JVM}, set()),
    ("L2-02-ru", "В Spring Boot с ChatClient ответ идёт потоком. Проверь порядок Advisor, отмену и тайм-аут на локальной заглушке.", {JVM}, set()),
    ("L2-03-en", "A JdbcTemplate batchUpdate leaves the first row behind when the second write throws. Diagnose the Spring transaction boundary and verify rollback on disposable PostgreSQL.", {JVM}, set()),
    ("L2-04-ru", "Разберись с JdbcClient в Spring: два запроса повторяют ключ заказа, нужно проверить идемпотентность, точность BigDecimal и транзакцию.", {JVM}, set()),
    ("L2-05-en", "The reactor reports BUILD SUCCESS from mvnw verify, but CatalogRepositoryIT never shows up in the Failsafe XML. Find which profile or include rule prevents the test from running.", {JVM}, set()),
    ("L2-06-ru", "Почему Maven Surefire отчитался об успехе, а нужный JUnit-метод пропущен? Сверь свежий XML и параметры тестового раннера.", {JVM}, set()),
    ("L2-07-en", "Review a Flyway table migration that adds a nullable delivery_window column, fills existing rows, then makes the column mandatory. Verify the upgrade and revision history on a disposable database.", {JVM, MIGRATION}, set()),
    ("L2-08-ru", "Для Java JUnit настрой PostgreSQL через Testcontainers: убедись, что тесты используют настоящий временный сервер, а данные из предыдущего теста не остаются.", {JVM}, set()),
    ("L3-readonly-en", "Inspect why Maven Failsafe integration test never appears in fresh XML; do not run tests.", {JVM}, set()),
    ("L3-readonly-ru", "Проверь, почему Maven Surefire не включил нужный JUnit-тест в свежий XML, тесты не запускай.", {JVM}, set()),
    ("L3-oauth", "Configure an OAuth provider for Spring Boot; review redirect URI and sessions.", set(), {JVM}),
    ("L3-stream", "Fix a Spring Boot streaming file download response and check client timeout.", set(), {JVM}),
    ("L3-batch", "Review a Spring Boot scheduled batch process that sends monthly notifications.", set(), {JVM}),
    ("L2-N01-js", "Diagnose why a JavaScript browser test is skipped by the Playwright runner; preserve the existing fixture.", set(), {JVM}),
    ("L2-N02-docs", "Update documentation to explain how the Spring AI ChatClient Advisor stream example is organized. This is a prose-only change; do not touch implementation or run tests.", set(), {JVM}),
    ("L2-N03-pom", "Review the changelog for an outdated dependency in pom.xml and compare the old and new Maven coordinates. Do not diagnose or run any tests.", set(), {JVM}),
    ("L2-N04-node", "Set up Testcontainers PostgreSQL in a Node.js TypeScript repository and assert a clean database between worker tests.", set(), {JVM}),
)

class JavaSpringProfileTests(unittest.TestCase):
    def test_java_specialist_and_contrast_cases(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for case_id, brief, required, excluded in CASES + SECOND_PASS_CASES:
                for budget in ("lean", "balanced"):
                    with self.subTest(case=case_id, budget=budget):
                        profile = catalog.select_profile(catalog.SKILLS, root, brief, budget, 4, 8000)
                        chosen = profile["selected"]
                        self.assertTrue(required <= set(chosen), chosen)
                        self.assertFalse(excluded & set(chosen), chosen)
                        self.assertEqual(len(chosen), len(set(chosen)))
                        self.assertLessEqual(len(chosen), 4)
                        self.assertLessEqual(profile["entrypoint_chars"], 8000)
            self.assertEqual(list(root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
