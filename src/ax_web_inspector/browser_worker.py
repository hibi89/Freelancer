"""Keep the guarded transport serialized even when an awaiter is cancelled."""
import asyncio


async def finish_thread(call, *args, **kwargs):
    """Wait for a bounded transport call to retire before releasing its lock.

    Cancelling asyncio.to_thread does not stop its underlying thread. The
    caller's existing transport deadline/cancellation guard limits that work;
    this wrapper does not start a replacement request or relax its limits.
    """
    worker = asyncio.create_task(asyncio.to_thread(call, *args, **kwargs))
    try:
        return await asyncio.shield(worker)
    except asyncio.CancelledError:
        # Additional cancellation requests must not release the transport lock
        # while the original worker still owns sockets or shared budget state.
        while not worker.done():
            try:
                await asyncio.shield(worker)
            except asyncio.CancelledError:
                continue
            except Exception:
                break
        if worker.done() and not worker.cancelled():
            worker.exception()
        raise
