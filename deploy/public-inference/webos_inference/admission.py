"""Keep the request owner alive across uncancellable database thread handoffs."""
import asyncio
import contextvars
from functools import partial


async def joined(function, *args, **kwargs):
    """Return the committed result and any deferred owner cancellation.

    Cancelling to_thread does not stop the thread. Keep a strong reference,
    consume its outcome and defer repeated cancellation until the owner knows
    whether it created a row. A database error still propagates.
    """
    # An executor future, unlike a child task, is not itself cancelled by
    # asyncio.run's blanket task cancellation during interpreter shutdown.
    call = partial(contextvars.copy_context().run, function, *args, **kwargs)
    work = asyncio.get_running_loop().run_in_executor(None, call)
    return await _join(work)


async def _join(work):
    cancelled = None
    while not work.done():
        try:
            # Wait for notification only. The original future is the sole
            # source of exceptions even if failure and cancellation coincide.
            await asyncio.wait((work,))
        except asyncio.CancelledError as exc:
            cancelled = exc
    return work.result(), cancelled


async def finish(store, row, status):
    _, cancelled = await joined(store.finish, row, status)
    if cancelled is not None:
        raise cancelled


async def admit(store, *args, **kwargs):
    row, cancelled = await joined(store.admit, *args, **kwargs)
    if cancelled is not None:
        if not row['replay'] and row.get('status', 'running') == 'running':
            await finish(store, row, 'cancelled')
        raise cancelled
    return row


async def drain(*tasks):
    # Keep shutdown cancellation from tearing down a finalizer, or cancelling
    # a newly created generation before it has entered its own try/finally.
    _, cancelled = await _join(asyncio.gather(*tasks, return_exceptions=True))
    if cancelled is not None:
        raise cancelled
