# PostgreSQL integration evidence with Testcontainers

The container runtime, image/server version and required database extensions are test prerequisites, not assumed capabilities. Use the project's supported connection-binding mechanism and verify the actual JDBC destination before applying migrations. A Spring test slice can choose a replacement datasource: confirm the intended PostgreSQL instance really receives the traffic. Keep transient ports and data isolated from existing environments.

Align container lifetime with application-context reuse. Design fixtures with explicit ownership of commits and cleanup; one test-managed transaction cannot roll back independent worker-thread commits. For a concurrency or rollback contract, use independent connections with bounded synchronization and a separate observer of the final durable state. Track the engine version and relevant settings.

A mock or an embedded database can support a distinct test layer but cannot establish PostgreSQL-specific behavior. If no compatible runtime is available, mark PostgreSQL integration BLOCKED and report the lower-layer evidence separately.

Primary reference: [Spring Boot Testcontainers integration](https://docs.spring.io/spring-boot/reference/testing/testcontainers.html). Consult the corresponding Boot and Testcontainers release documentation and PostgreSQL contract before running a live fixture.
