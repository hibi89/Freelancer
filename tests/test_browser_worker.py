import asyncio
import threading
import unittest
from ax_web_inspector.browser_worker import finish_thread


class BrowserWorkerTests(unittest.IsolatedAsyncioTestCase):
    async def test_success_and_exception(self):
        self.assertEqual(await finish_thread(lambda x, *, y: x+y, 2, y=3), 5)
        def fail():
            raise ValueError('fixture')
        with self.assertRaisesRegex(ValueError, 'fixture'):
            await finish_thread(fail)

    async def test_cancel_keeps_lock_until_worker_retires(self):
        started, release = threading.Event(), threading.Event()
        lock = asyncio.Lock()
        events = []
        def first():
            started.set()
            if not release.wait(2):
                raise RuntimeError('fixture timeout')
            events.append('retired')
        async def run(call):
            async with lock:
                return await finish_thread(call)
        a = asyncio.create_task(run(first))
        try:
            self.assertTrue(await asyncio.to_thread(started.wait, 1))
            a.cancel()
            await asyncio.sleep(.01)
            a.cancel()
            b = asyncio.create_task(run(lambda: events.append('second')))
            await asyncio.sleep(.01)
            self.assertFalse(a.done())
            self.assertFalse(b.done())
            self.assertEqual(events, [])
            release.set()
            with self.assertRaises(asyncio.CancelledError):
                await a
            await b
            self.assertEqual(events, ['retired', 'second'])
        finally:
            release.set()
            await asyncio.gather(a, return_exceptions=True)

    async def test_cancelled_worker_failure_does_not_replace_cancel(self):
        started, release = threading.Event(), threading.Event()
        def fail():
            started.set()
            release.wait(2)
            raise ValueError('fixture')
        task = asyncio.create_task(finish_thread(fail))
        try:
            self.assertTrue(await asyncio.to_thread(started.wait, 1))
            task.cancel()
            await asyncio.sleep(.01)
            release.set()
            with self.assertRaises(asyncio.CancelledError):
                await task
        finally:
            release.set()
            await asyncio.gather(task, return_exceptions=True)
