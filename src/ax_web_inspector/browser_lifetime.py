"""Keep browser sessions and their Windows process trees inside one owner."""
import asyncio
from contextlib import asynccontextmanager, suppress
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from .scope import ScopeError


CLOSE_SECONDS = 6


async def finish_cleanup(operation):
    """Let cleanup finish even if the caller receives repeated cancellation."""
    task = asyncio.create_task(operation)
    interrupted = False
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            if not task.cancelled():
                interrupted = True
        except Exception:
            break
    result = task.result()
    if interrupted:
        raise asyncio.CancelledError
    return result


class BrowserSession:
    def __init__(self, playwright, job, scratch, prefix, progress, *, driver=None):
        self.chromium = playwright.chromium
        self.job = job
        self.scratch = scratch
        self.driver = driver
        self._prefix = prefix
        self._progress = progress
        self._browser_process = None

    async def launch(self, **options):
        browser = await self.chromium.launch(**options)
        if self.job is not None:
            session = await browser.new_browser_cdp_session()
            try:
                info = await session.send('SystemInfo.getProcessInfo')
                pid, = (process['id'] for process in info['processInfo'] if process['type'] == 'browser')
                self._browser_process = self.job.observe(pid)
            except (KeyError, ValueError, OSError):
                raise ScopeError('BROWSER_PROCESS_OWNERSHIP_FAILED') from None
            finally:
                await session.detach()
        return browser

    def release(self):
        if self._browser_process is not None:
            self.job.forget(self._browser_process)

    async def _cleanup(self, operation, label):
        from playwright.async_api import Error

        started = time.monotonic()
        self._progress(f'{label} 정리 시작')
        try:
            await asyncio.wait_for(operation, CLOSE_SECONDS)
        except TimeoutError:
            self._progress(f'{label} 정리 시간 초과')
            await self._reap()
            raise ScopeError(f'{self._prefix}_CLEANUP_DELAYED') from None
        except (OSError, Error):
            self._progress(f'{label} 정리 실패')
            await self._reap()
            raise ScopeError(f'{self._prefix}_CLEANUP_FAILED') from None
        except ScopeError:
            self._progress(f'{label} 정리 실패')
            await self._reap()
            raise
        self._progress(f'{label} 정리 완료 · {time.monotonic()-started:.3f}초')

    async def _reap(self):
        if self.job is not None:
            try:
                await self.job.reap(CLOSE_SECONDS)
            except (OSError, TimeoutError):
                raise ScopeError(f'{self._prefix}_CLEANUP_FAILED') from None
            self._progress('Windows 작업 개체로 소유 프로세스 회수 · 잔존 0개')

    async def cleanup(self, operation, label):
        await finish_cleanup(self._cleanup(operation, label))

    async def close_browser(self, browser, label, *, request_close=None):
        async def close():
            if request_close is None:
                await browser.close()
            else:
                await request_close()
            if self._browser_process is not None:
                await self.job.wait_for_exit(self._browser_process)

        await self.cleanup(close(), label)


def _driver_transport(job, scratch, loop):
    # Only the Windows driver bootstrap depends on Playwright internals.
    # Use its existing framing, message dispatch and run-driver entry point.
    from playwright._impl._driver import compute_driver_executable, get_driver_env
    from playwright._impl._transport import PipeTransport, _get_stderr_fileno

    class OwnedTransport(PipeTransport):
        async def connect(self):
            self._stopped_future = loop.create_future()
            environment = get_driver_env()
            if getattr(sys, 'frozen', False):
                environment.setdefault('PLAYWRIGHT_BROWSERS_PATH', '0')
            environment.update(TEMP=str(scratch), TMP=str(scratch), TMPDIR=str(scratch))
            node, cli = compute_driver_executable()
            startup = subprocess.STARTUPINFO()
            startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow = subprocess.SW_HIDE
            self._proc = await asyncio.create_subprocess_exec(
                node, cli, 'run-driver', stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=_get_stderr_fileno(), limit=32768, env=environment,
                startupinfo=startup,
            )
            try:
                # No launch request can reach Node until the pipe is published.
                job.attach(self._proc)
            except (OSError, AttributeError):
                with suppress(ProcessLookupError):
                    self._proc.kill()
                await self._proc.communicate()
                raise ScopeError('BROWSER_PROCESS_OWNERSHIP_FAILED') from None
            self._output = self._proc.stdin

    return OwnedTransport(loop)


async def _stop_windows_driver(connection, driver, job, prefix, progress, disposable):
    started = time.monotonic()
    try:
        if disposable:
            # Once the audit client and context have retired, the job owns the
            # entire disposable browser. Its exit cannot depend on a CDP
            # Browser.close response after the Lighthouse trace.
            progress('Lighthouse 브라우저 정리 시작 · Windows 작업 개체')
            if getattr(connection._transport, '_output', None) is not None:
                connection._transport.request_stop()
            await job.reap(CLOSE_SECONDS)
            await asyncio.wait_for(asyncio.shield(driver), CLOSE_SECONDS)
            connection.cleanup()
            progress(f'Lighthouse 브라우저 정리 완료 · {time.monotonic()-started:.3f}초 · 소유 프로세스 0개')
            return
        if not driver.done():
            # If bootstrap failed before publishing stdin, there is no
            # browser to close. Retire bootstrap before releasing the job.
            if getattr(connection._transport, '_output', None) is not None:
                await asyncio.wait_for(connection.stop_async(), CLOSE_SECONDS)
            await asyncio.wait_for(asyncio.shield(driver), CLOSE_SECONDS)
        else:
            driver.exception()  # Startup errors were handled by the caller.
        remaining = job.active()
        if remaining:
            # The driver and browser shutdown were handled above. Some Chrome
            # helpers outlive the browser process and still belong to the job.
            await job.reap(CLOSE_SECONDS)
            progress(f'Windows 작업 개체 보조 프로세스 {remaining}개 회수 · 잔존 0개')
        progress(f'Playwright 드라이버 정리 완료 · {time.monotonic()-started:.3f}초 · 소유 프로세스 0개')
    except (TimeoutError, OSError):
        try:
            await job.reap(CLOSE_SECONDS)
            progress('Windows 작업 개체로 소유 프로세스 회수 · 잔존 0개')
        except (OSError, TimeoutError):
            raise ScopeError(f'{prefix}_CLEANUP_FAILED') from None
        raise ScopeError(f'{prefix}_CLEANUP_DELAYED') from None
    finally:
        if not driver.done():
            driver.cancel()
            with suppress(asyncio.CancelledError):
                await driver
        # A transport failure can race with driver shutdown. Consume it when
        # the caller was already handling the failure or cancellation.
        for future in (connection.playwright_future, connection._transport.on_error_future):
            if future.done() and not future.cancelled():
                future.exception()


async def _remove_scratch(scratch, prefix, progress):
    started = time.monotonic()
    while True:
        try:
            scratch.cleanup()
        except OSError as exc:
            # Windows can keep a file locked briefly after the job is empty.
            if getattr(exc, 'winerror', None) not in (32, 33, 145) or time.monotonic() - started >= CLOSE_SECONDS:
                raise ScopeError(f'{prefix}_PROFILE_CLEANUP_FAILED') from None
            await asyncio.sleep(.1)
        else:
            progress(f'전용 Chromium 임시 폴더 정리 완료 · {time.monotonic()-started:.3f}초')
            return


@asynccontextmanager
async def managed_playwright(*, prefix='BROWSER', progress=lambda _: None, disposable=False):
    if os.name != 'nt':
        from playwright.async_api import async_playwright
        async with async_playwright() as playwright:
            yield BrowserSession(playwright, None, None, prefix, progress)
        return

    from playwright._impl._connection import Connection
    from playwright._impl._object_factory import create_remote_object
    from playwright.async_api import Playwright
    from .windows_job import WindowsJob

    scratch = TemporaryDirectory(prefix='axwi-chromium-')
    job = None
    try:
        try:
            job = WindowsJob()
        except OSError:
            raise ScopeError('BROWSER_PROCESS_OWNERSHIP_FAILED') from None
        loop = asyncio.get_running_loop()
        root = Path(scratch.name).resolve()
        transport = _driver_transport(job, root, loop)
        connection = Connection(None, create_remote_object, transport, loop)
        driver = loop.create_task(connection.run())
        try:
            initialized = connection.playwright_future
            done, _ = await asyncio.wait(
                (initialized, transport.on_error_future, driver),
                timeout=15, return_when=asyncio.FIRST_COMPLETED,
            )
            if driver in done:
                driver.result()
                raise ScopeError('PLAYWRIGHT_RUNTIME_UNAVAILABLE')
            if transport.on_error_future in done:
                transport.on_error_future.result()
            if initialized not in done:
                raise ScopeError('PLAYWRIGHT_RUNTIME_UNAVAILABLE')
            session = BrowserSession(Playwright(initialized.result()), job, root, prefix, progress, driver=driver)
            try:
                yield session
            finally:
                session.release()
        finally:
            await finish_cleanup(_stop_windows_driver(connection, driver, job, prefix, progress, disposable))
    finally:
        if job is not None:
            # Last-handle close also kills job members if Python exits early.
            job.close()
        await finish_cleanup(_remove_scratch(scratch, prefix, progress))
