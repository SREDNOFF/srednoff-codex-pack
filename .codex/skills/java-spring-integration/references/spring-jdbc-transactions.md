# Spring JDBC transactions

Trace the request from service entry through the transaction owner to committed state. Identify the existing template/client and transaction interception mode. When proxies are in use, a call from one method to another within the same object is not intercepted like an invocation through the proxy. The concrete exception and configured rollback rules matter as well.

Respect the project's JDBC abstraction. Bind data values as parameters. Review constraint-backed business identity and distinguish a legitimate replay from a conflicting changed request; a successful method return alone is not evidence that the full unit of work committed.

Use a fixture with an inventory reservation and a derived stock value. Demonstrate the expected committed rows when a local dependency fails between steps. A separate observer should see the durable result. For concurrency or isolation, require representative disposable PostgreSQL evidence and delegate isolation/retry reasoning to the existing database-engineer-agent.

Primary references for the installed Spring version: [transaction annotations and proxy semantics](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html), [rollback behavior](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/rolling-back.html).
