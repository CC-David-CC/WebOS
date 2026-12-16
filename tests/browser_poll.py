"""Wait for a resolved JavaScript predicate in synchronous Playwright checks."""
from time import monotonic


def wait_for_result(page, expression, *, arg=None, timeout=30_000):
    # Playwright's wait_for_function can treat the Promise as truthy and
    # return a handle to false. Evaluate the actual result on each attempt.
    end = monotonic() + timeout / 1000
    while True:
        if page.evaluate(expression, arg):
            return
        if monotonic() >= end:
            raise TimeoutError('The resolved browser predicate did not become true')
        page.wait_for_timeout(50)
