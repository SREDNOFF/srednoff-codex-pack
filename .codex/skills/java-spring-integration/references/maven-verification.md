# Maven verification

Start from the module and wrapper used by its CI. Inspect Java release/toolchain, parent POM, active profiles, plugin versions, execution bindings and skip conditions. Effective settings can contain private endpoints or configuration; keep the review local and report only needed, redacted values. Check lifecycle hooks for external writes before running anything beyond a local build.

Unit results from Surefire do not cover the Failsafe integration phase. Run the project's complete verification lifecycle when the fixture and bound actions are safe. Do not invent a Failsafe binding where the project has none. Because the integration-test phase normally relies on subsequent cleanup and verification, select the supported lifecycle rather than ending a run early at that phase.

Record the expected module, fully qualified class and exact case identities. Read reports tied to this clean, isolated run: a stale report, a skipped method or a successful unrelated suite does not prove execution. If test selection changes, verify the expected methods rather than relying solely on counts. Coverage and mutation totals concern separate quality questions.

A local exercise: `python -B references/test_maven_report_receipt.py -v` from the skill directory. It compares exact test identity and run metadata against fabricated XML. The run IDs in the example are externally supplied metadata, not Maven XML fields. No Maven, Java, Spring, database or provider executes. It is not a general report parser.

Primary references for the installed plugin version: [Failsafe lifecycle](https://maven.apache.org/surefire/maven-failsafe-plugin/index.html), [Failsafe verify parameters](https://maven.apache.org/surefire/maven-failsafe-plugin/verify-mojo.html).
