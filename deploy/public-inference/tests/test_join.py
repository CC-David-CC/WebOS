"""Standalone regression for cancellation concurrent with failed commit."""
import asyncio
import gc
import importlib.util
from pathlib import Path
import sys
import threading
import unittest

spec = importlib.util.spec_from_file_location("admission", Path(__file__).resolve().parents[1]/"webos_inference/admission.py")
admission = importlib.util.module_from_spec(spec)
spec.loader.exec_module(admission)


class Failure(unittest.IsolatedAsyncioTestCase):
    async def test_failure_is_observed_once(self):
        loop = asyncio.get_running_loop()
        errors = []
        loop.set_exception_handler(lambda _, context: errors.append(context["message"]))
        try:
            for i in range(100):
                started = asyncio.Event()
                gate = threading.Event()
                calls = []

                def commit():
                    calls.append("attempt")
                    loop.call_soon_threadsafe(started.set)
                    if not gate.wait(3):
                        raise AssertionError("watchdog")
                    raise ValueError("admission failed")

                owner = asyncio.create_task(admission.joined(commit))
                await asyncio.wait_for(started.wait(), 2)
                if i % 2:
                    gate.set()
                owner.cancel()
                gate.set()
                await asyncio.sleep(0)
                owner.cancel()
                with self.assertRaisesRegex(ValueError, "admission failed"):
                    await owner
                self.assertEqual(calls,["attempt"])
                del owner
            await asyncio.sleep(0)
            gc.collect()
            await asyncio.sleep(0)
            self.assertEqual(errors,[])
        finally:
            loop.set_exception_handler(None)


if __name__ == "__main__":
    print(sys.version)
    unittest.main()
