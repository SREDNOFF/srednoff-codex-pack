# Python asyncio: ownership and cancellation

Adapted from Seth Hobson's MIT resource acquisition and producer/consumer
examples; see [third-party notices](THIRD_PARTY_NOTICES.md).

- `TaskGroup` and `asyncio.timeout()` require Python 3.11+. In a group,
  the first non-cancellation failure cancels siblings and the group waits
  for their cleanup. On exit, inspect the exception group, not just its
  wrapper. Plain `gather` does not enforce the same sibling cancellation.
- Pair each successful `queue.get()` with exactly one `task_done()` in
  `finally`; do not call it if cancellation happened before acquisition.
  Queue accounting does not prove the item was processed durably. Define
  retry or acknowledgement separately before calling a drain "complete".
- Prefer an async context manager for resource exit. Cleanup must run even
  when cancellation intersects connection acquisition. Do not suppress
  cancellation or leave cleanup unowned in a detached task.
- Cancellation of an await on `to_thread` does not forcibly stop already
  running synchronous work. Bound that work separately; preserve its
  side-effect ownership. Timeouts and concurrency limits solve different
  problems; a semaphore is not a rate limiter.
- Confirm exception-group and cancellation-count behavior on the target
  minor release before using a test about simultaneous internal/external
  cancellation. Start with the single-cancellation invariant.
- Python 3.13+ adds [`Queue.shutdown()`](https://docs.python.org/3.13/library/asyncio-queue.html#asyncio.Queue.shutdown).
  Graceful shutdown permits draining queued work; immediate shutdown can
  release `join()` despite discarded work. Track completed and discarded
  item IDs separately, reject new work after shutdown, and do not infer
  durable processing from `join()` alone. On older versions retain the
  existing explicit shutdown mechanism, not a call to an unavailable API.

From this skill directory run
`python references/test_asyncio_ownership.py` on Python 3.11+.
The fixture forces "sibling entered" before failure and proves group exit
does not occur before cancellation cleanup.

The same file includes graceful and immediate queue-shutdown fixtures on
Python 3.13+; earlier versions report those cases as skipped, not passed.

Run `python -B references/test_executor_ownership.py` on Python 3.11+ for a
separate standard-library executor rehearsal. It cancels the asyncio wrapper
only after the worker starts, proves the concurrent future is still running,
then releases it and observes its real completion and synthetic late outcome.
This models one thread-backed call; it does not prove a specific external
client can cancel its work or that a retry is safe.
