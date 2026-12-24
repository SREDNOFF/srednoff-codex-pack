import asyncio
import unittest


@unittest.skipUnless(hasattr(asyncio, "TaskGroup"), "Python 3.11+ required")
class TaskGroupOwnershipTest(unittest.IsolatedAsyncioTestCase):
    async def test_group_waits_for_sibling_cleanup_on_child_failure(self):
        started = asyncio.Event()
        cleaned = asyncio.Event()

        async def worker():
            started.set()
            try:
                await asyncio.Future()
            finally:
                cleaned.set()

        async def failing_child():
            await started.wait()
            raise LookupError("fixture")

        async def supervise():
            async with asyncio.TaskGroup() as group:
                group.create_task(worker())
                group.create_task(failing_child())

        with self.assertRaises(ExceptionGroup) as caught:
            await asyncio.wait_for(supervise(), timeout=2)
        self.assertEqual([type(error) for error in caught.exception.exceptions], [LookupError])
        self.assertTrue(cleaned.is_set())


@unittest.skipUnless(hasattr(asyncio.Queue, "shutdown"), "Python 3.13+ required for queue shutdown")
class QueueShutdownTests(unittest.IsolatedAsyncioTestCase):
    async def test_graceful_shutdown_drains_and_rejects_new_work(self):
        queue = asyncio.Queue(maxsize=2)
        queued = ("a", "b")
        for item in queued:
            queue.put_nowait(item)
        queue.shutdown()
        with self.assertRaises(asyncio.QueueShutDown):
            queue.put_nowait("c")
        completed = []
        for _ in queued:
            completed.append(await asyncio.wait_for(queue.get(), timeout=2))
            queue.task_done()
        await asyncio.wait_for(queue.join(), timeout=2)
        self.assertEqual(completed, list(queued))
        self.assertEqual(set(queued) - set(completed), set())
        with self.assertRaises(asyncio.QueueShutDown):
            queue.get_nowait()

    async def test_immediate_shutdown_does_not_prove_processing(self):
        queue = asyncio.Queue(maxsize=2)
        queued = ("a", "b")
        for item in queued:
            queue.put_nowait(item)
        completed = []
        queue.shutdown(immediate=True)
        await asyncio.wait_for(queue.join(), timeout=2)
        self.assertEqual(completed, [])
        self.assertEqual(set(queued) - set(completed), {"a", "b"})
        with self.assertRaises(asyncio.QueueShutDown):
            queue.get_nowait()


if __name__ == "__main__":
    unittest.main()
