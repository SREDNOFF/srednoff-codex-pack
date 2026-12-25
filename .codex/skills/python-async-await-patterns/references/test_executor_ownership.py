"""Deterministic local proof that cancelling an await does not stop a running worker."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import unittest


class ExecutorOwnershipTest(unittest.IsolatedAsyncioTestCase):
    async def test_cancelled_await_does_not_discard_running_worker_outcome(self):
        loop = asyncio.get_running_loop()
        started = asyncio.Event()
        release = Event()

        def worker():
            loop.call_soon_threadsafe(started.set)
            if not release.wait(timeout=5):
                raise TimeoutError("fixture worker was not released")
            return "committed"  # Synthetic outcome, no I/O.

        with ThreadPoolExecutor(max_workers=1) as executor:
            work = executor.submit(worker)
            awaiting = asyncio.wrap_future(work)
            try:
                await asyncio.wait_for(started.wait(), timeout=2)
                self.assertTrue(work.running())
                self.assertTrue(awaiting.cancel())
                with self.assertRaises(asyncio.CancelledError):
                    await awaiting
                # The cancelled asyncio future is not evidence of worker completion.
                self.assertTrue(awaiting.cancelled())
                self.assertTrue(work.running())
                self.assertFalse(work.done())
            finally:
                release.set()
                # Observe the real future again; the cancelled wrapper cannot do so.
                outcome = await asyncio.wait_for(asyncio.wrap_future(work), timeout=2)
            self.assertTrue(work.done())
            self.assertFalse(work.cancelled())
            self.assertEqual(outcome, "committed")


if __name__ == "__main__":
    unittest.main()
