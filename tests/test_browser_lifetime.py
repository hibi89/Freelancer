import asyncio
from contextlib import suppress
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from ax_web_inspector.browser_lifetime import managed_playwright
from ax_web_inspector.scope import ScopeError


@unittest.skipUnless(os.name == 'nt' and os.environ.get('AX_CHROMIUM'), 'Windows Chromium required')
class WindowsBrowserLifetimeTests(unittest.IsolatedAsyncioTestCase):
    async def test_failed_close_reaps_only_the_owned_tree(self):
        # A live sibling must survive both forced cleanup paths.
        outside = await asyncio.create_subprocess_exec(
            sys.executable, '-c', 'import time; time.sleep(60)',
            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.DEVNULL,
        )
        try:
            async def stalled():
                await asyncio.Event().wait()

            async def failed():
                raise OSError('simulated close failure')

            for operation, reason in ((stalled, 'BROWSER_CLEANUP_DELAYED'), (failed, 'BROWSER_CLEANUP_FAILED')):
                with self.subTest(reason=reason):
                    async with managed_playwright() as session:
                        scratch = session.scratch
                        browser = await session.launch(executable_path=os.environ['AX_CHROMIUM'],
                                                       chromium_sandbox=True)
                        self.assertGreater(session.job.active(), 1)
                        with self.assertRaises(OSError):
                            session.job.observe(outside.pid)
                        with patch('ax_web_inspector.browser_lifetime.CLOSE_SECONDS', 1):
                            with self.assertRaisesRegex(ScopeError, reason):
                                await session.close_browser(browser, 'fixture', request_close=operation)
                        self.assertEqual(session.job.active(), 0)
                        self.assertIsNone(outside.returncode)
                    self.assertFalse(scratch.exists())
        finally:
            with suppress(ProcessLookupError):
                outside.kill()
            await outside.wait()

    async def test_launch_failure_clears_driver_and_scratch(self):
        from playwright.async_api import Error

        async with managed_playwright() as session:
            scratch = session.scratch
            with self.assertRaises(Error):
                await session.launch(executable_path=str(Path(scratch) / 'missing.exe'),
                                     chromium_sandbox=True)
            self.assertEqual(session.job.active(), 1)
        self.assertFalse(scratch.exists())

    async def test_disposable_browser_closes_when_caller_is_cancelled(self):
        ready = asyncio.Event()
        progress = []
        scratch = None

        async def run():
            nonlocal scratch
            async with managed_playwright(prefix='LIGHTHOUSE', disposable_label='Lighthouse 브라우저',
                                          progress=progress.append) as session:
                scratch = session.scratch
                await session.launch(executable_path=os.environ['AX_CHROMIUM'], chromium_sandbox=True)
                ready.set()
                await asyncio.Event().wait()

        task = asyncio.create_task(run())
        try:
            await asyncio.wait_for(ready.wait(), 15)
        finally:
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertFalse(scratch.exists())
        self.assertTrue(any('소유 프로세스 0개' in line for line in progress))
