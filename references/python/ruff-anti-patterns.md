<!-- COMPILED-REFERENCE: id=ruff-community-anti-patterns | kind=ruff_json | origin=ruff rule --all --output-format json (astral-sh/ruff, 52k+ Stars) | license=MIT | sha256=64c7f3381f2388d591a12773b14e2ed8c5e9cb93b3ea1742bec577c1a1ffdb64 -->

# Ruff Aggregated Python Anti-Patterns (Bugbear, Tryceratops, Blind-Except, Async, Ruff)

---

## `B006` — `mutable-parameter-default` (upstream: `flake8-bugbear`)

### What it does
Checks for uses of mutable objects as function parameter defaults.

### Why is this bad?
Function defaults are evaluated once, when the function is defined.

The same mutable object is then shared across all calls to the function.
If the object is modified, those modifications will persist across calls,
which can lead to unexpected behavior.

Instead, prefer to use immutable data structures, or take `None` as a
default, and initialize a new mutable object inside the function body
for each call.

Parameters with immutable type annotations will be ignored by this rule.
Types outside of the standard library can be marked as immutable with the
[`lint.flake8-bugbear.extend-immutable-calls`] configuration option.

### Known problems
Mutable parameter defaults can be used intentionally to cache computation
results. Replacing the default with `None` or an immutable data structure
does not work for such usages. Instead, prefer the `@functools.lru_cache`
decorator from the standard library.

### Example
```python
def add_to_list(item, some_list=[]):
    some_list.append(item)
    return some_list

l1 = add_to_list(0)  # [0]
l2 = add_to_list(1)  # [0, 1]
```

Use instead:
```python
def add_to_list(item, some_list=None):
    if some_list is None:
        some_list = []
    some_list.append(item)
    return some_list

l1 = add_to_list(0)  # [0]
l2 = add_to_list(1)  # [1]
```

---

## `B008` — `function-call-in-parameter-default` (upstream: `flake8-bugbear`)

### What it does
Checks for function calls in parameter defaults.

### Why is this bad?
Any function call that's used as a parameter default will only be performed
once, at definition time. The returned value will then be reused by all
calls to the function, which can lead to unexpected behaviour.

Parameters with immutable type annotations will be ignored by this rule.
Those whose default values are `NewType` calls where the original type
is immutable are also ignored, as are instantiations of frozen dataclasses.

Calls and types outside of the standard library can be marked as an exception
to this rule with the [`lint.flake8-bugbear.extend-immutable-calls`] configuration option.

### Example

```python
def create_list() -> list[int]:
    return [1, 2, 3]

def mutable_default(arg: list[int] = create_list()) -> list[int]:
    arg.append(4)
    return arg
```

Use instead:

```python
def better(arg: list[int] | None = None) -> list[int]:
    if arg is None:
        arg = create_list()

    arg.append(4)
    return arg
```

If the use of a singleton is intentional, assign the result call to a
module-level variable, and use that variable as the parameter default:

```python
ERROR = ValueError("Hosts weren't successfully added")

def add_host(error: Exception = ERROR) -> None: ...
```

---

## `B009` — `getattr-with-constant` (upstream: `flake8-bugbear`)

### What it does
Checks for uses of `getattr` that take a constant attribute value as an
argument (e.g., `getattr(obj, "foo")`).

### Why is this bad?
`getattr` is used to access attributes dynamically. If the attribute is
defined as a constant, it is no safer than a typical property access. When
possible, prefer property access over `getattr` calls, as the former is
more concise and idiomatic.

### Example
```python
getattr(obj, "foo")
```

Use instead:
```python
obj.foo
```

### Fix safety
The fix is marked as unsafe for attribute names that are not in NFKC (Normalization Form KC)
normalization. Python normalizes identifiers using NFKC when using attribute access syntax
(e.g., `obj.attr`), but does not normalize string arguments passed to `getattr`. Rewriting
`getattr(obj, "ſ")` to `obj.ſ` would be interpreted as `obj.s` at runtime, changing behavior.

Additionally, the fix is marked as unsafe if the expression contains comments,
as the replacement may remove comments attached to the original `getattr` call.

For example, the long s character `"ſ"` normalizes to `"s"` under NFKC, so:
```python
# This accesses an attribute with the exact name "ſ" (if it exists)
value = getattr(obj, "ſ")

# But this would normalize to "s" and access a different attribute
obj.ſ  # This is interpreted as obj.s, not obj.ſ
```

---

## `B010` — `setattr-with-constant` (upstream: `flake8-bugbear`)

### What it does
Checks for uses of `setattr` that take a constant attribute value as an
argument (e.g., `setattr(obj, "foo", 42)`).

### Why is this bad?
`setattr` is used to set attributes dynamically. If the attribute is
defined as a constant, it is no safer than a typical property access. When
possible, prefer property access over `setattr` calls, as the former is
more concise and idiomatic.

### Example
```python
setattr(obj, "foo", 42)
```

Use instead:
```python
obj.foo = 42
```

### Fix safety
The fix is marked as unsafe for attribute names that are not in NFKC (Normalization Form KC)
normalization. Python normalizes identifiers using NFKC when using attribute access syntax
(e.g., `obj.attr = value`), but does not normalize string arguments passed to `setattr`.
Rewriting `setattr(obj, "ſ", 1)` to `obj.ſ = 1` would be interpreted as `obj.s = 1` at
runtime, changing behavior.

Additionally, the fix is marked as unsafe if the expression contains comments,
as the replacement may remove comments attached to the original `setattr` call.

For example, the long s character `"ſ"` normalizes to `"s"` under NFKC, so:
```python
# This creates an attribute with the exact name "ſ"
setattr(obj, "ſ", 1)
getattr(obj, "ſ")  # Returns 1

# But this would normalize to "s" and set a different attribute
obj.ſ = 1  # This is interpreted as obj.s = 1, not obj.ſ = 1
```

### Known issues
In some cases, a type checker may be able to analyze an assignment more
thoroughly than a `setattr` call. Applying the fix in such cases may result
in new type checking diagnostics, even if the runtime behavior of the code
is unchanged.

---

## `B012` — `jump-statement-in-finally` (upstream: `flake8-bugbear`)

### What it does
Checks for `break`, `continue`, and `return` statements in `finally`
blocks.

### Why is this bad?
The use of `break`, `continue`, and `return` statements in `finally` blocks
can cause exceptions to be silenced.

`finally` blocks execute regardless of whether an exception is raised. If a
`break`, `continue`, or `return` statement is reached in a `finally` block,
any exception raised in the `try` or `except` blocks will be silenced.

### Example
```python
def speed(distance, time):
    try:
        return distance / time
    except ZeroDivisionError:
        raise ValueError("Time cannot be zero")
    finally:
        return 299792458  # `ValueError` is silenced
```

Use instead:
```python
def speed(distance, time):
    try:
        return distance / time
    except ZeroDivisionError:
        raise ValueError("Time cannot be zero")
```

---

## `B023` — `function-uses-loop-variable` (upstream: `flake8-bugbear`)

### What it does
Checks for function definitions that use a loop variable.

### Why is this bad?
The loop variable is not bound in the function definition, so it will always
have the value it had in the last iteration when the function is called.

Instead, consider using a default argument to bind the loop variable at
function definition time. Or, use `functools.partial`.

### Example
```python
adders = [lambda x: x + i for i in range(3)]
values = [adder(1) for adder in adders]  # [3, 3, 3]
```

Use instead:
```python
adders = [lambda x, i=i: x + i for i in range(3)]
values = [adder(1) for adder in adders]  # [1, 2, 3]
```

Or:
```python
from functools import partial

adders = [partial(lambda x, i: x + i, i=i) for i in range(3)]
values = [adder(1) for adder in adders]  # [1, 2, 3]
```

---

## `B904` — `raise-without-from-inside-except` (upstream: `flake8-bugbear`)

### What it does
Checks for `raise` statements in exception handlers that lack a `from`
clause.

### Why is this bad?
In Python, `raise` can be used with or without an exception from which the
current exception is derived. This is known as exception chaining. When
printing the stack trace, chained exceptions are displayed in such a way
so as make it easier to trace the exception back to its root cause.

When raising a new exception from within an `except` clause, it's recommended to
include a `from` clause to explicitly set the exception's cause. Without it,
Python will implicitly chain from the current exception (setting `__context__`),
but the `__cause__` attribute won't be set, which may make debugging slightly
more difficult.

### Example
```python
try:
    ...
except FileNotFoundError:
    if ...:
        raise RuntimeError("...")
    else:
        raise UserWarning("...")
```

Use instead:
```python
try:
    ...
except FileNotFoundError as exc:
    if ...:
        raise RuntimeError("...") from None
    else:
        raise UserWarning("...") from exc
```

---

## `BLE001` — `catch-exception-or-base-exception` (upstream: `flake8-blind-except`)

### What it does
Checks for `except` clauses that catch all exceptions.  This includes
`except BaseException` and `except Exception`.

### Why is this bad?
Overly broad `except` clauses can lead to unexpected behavior, such as
catching `KeyboardInterrupt` or `SystemExit` exceptions that prevent the
user from exiting the program.

Instead of catching all exceptions, catch only those that are expected to
be raised in the `try` block.

### Example
```python
try:
    foo()
except BaseException:
    ...
```

Use instead:
```python
try:
    foo()
except FileNotFoundError:
    ...
```

Exceptions that are re-raised will _not_ be flagged, as they're expected to
be caught elsewhere:
```python
try:
    foo()
except BaseException:
    raise
```

Exceptions that are logged with `exc_info` enabled will
_not_ be flagged, as this is a common pattern for propagating exception
traces:
```python
try:
    foo()
except BaseException:
    logging.exception("Something went wrong")
```

---

## `S110` — `try-except-pass` (upstream: `flake8-bandit`)

### What it does
Checks for uses of the `try`-`except`-`pass` pattern.

### Why is this bad?
The `try`-`except`-`pass` pattern suppresses all exceptions. Suppressing
exceptions may hide errors that could otherwise reveal unexpected behavior,
security vulnerabilities, or malicious activity. Instead, consider logging
the exception.

### Example
```python
try:
    ...
except Exception:
    pass
```

Use instead:
```python
import logging

try:
    ...
except Exception as exc:
    logging.exception("Exception occurred")
```

---

## `S112` — `try-except-continue` (upstream: `flake8-bandit`)

### What it does
Checks for uses of the `try`-`except`-`continue` pattern.

### Why is this bad?
The `try`-`except`-`continue` pattern suppresses all exceptions.
Suppressing exceptions may hide errors that could otherwise reveal
unexpected behavior, security vulnerabilities, or malicious activity.
Instead, consider logging the exception.

### Example
```python
import logging

while predicate:
    try:
        ...
    except Exception:
        continue
```

Use instead:
```python
import logging

while predicate:
    try:
        ...
    except Exception as exc:
        logging.exception("Error occurred")
```

---

## `TRY002` — `raise-exception-or-base-exception` (upstream: `tryceratops`)

### What it does
Checks for code that raises `Exception` or `BaseException` directly.

### Why is this bad?
Handling such exceptions requires the use of `except Exception` or
`except BaseException`. These will capture almost _any_ raised exception,
including failed assertions, division by zero, and more.

Prefer to raise your own exception, or a more specific built-in
exception, so that you can avoid over-capturing exceptions that you
don't intend to handle.

### Example
```python
def main_function():
    if not cond:
        raise Exception()

def consumer_func():
    try:
        do_step()
        prepare()
        main_function()
    except Exception:
        logger.error("Oops")
```

Use instead:
```python
def main_function():
    if not cond:
        raise CustomException()

def consumer_func():
    try:
        do_step()
        prepare()
        main_function()
    except CustomException:
        logger.error("Main function failed")
    except Exception:
        logger.error("Oops")
```

---

## `TRY004` — `type-check-without-type-error` (upstream: `tryceratops`)

### What it does
Checks for type checks that do not raise `TypeError`.

### Why is this bad?
The Python documentation states that `TypeError` should be raised upon
encountering an inappropriate type.

### Example
```python
def foo(n: int):
    if isinstance(n, int):
        pass
    else:
        raise ValueError("n must be an integer")
```

Use instead:
```python
def foo(n: int):
    if isinstance(n, int):
        pass
    else:
        raise TypeError("n must be an integer")
```

---

## `TRY201` — `verbose-raise` (upstream: `tryceratops`)

### What it does
Checks for needless exception names in `raise` statements.

### Why is this bad?
It's redundant to specify the exception name in a `raise` statement if the
exception is being re-raised.

### Example
```python
def foo():
    try:
        ...
    except ValueError as exc:
        raise exc
```

Use instead:
```python
def foo():
    try:
        ...
    except ValueError:
        raise
```

### Fix safety
This rule's fix is marked as unsafe, as it doesn't properly handle bound
exceptions that are shadowed between the `except` and `raise` statements.

---

## `TRY300` — `try-consider-else` (upstream: `tryceratops`)

### What it does
Checks for `return` statements in `try` blocks.

### Why is this bad?
The `try`-`except` statement has an `else` clause for code that should
run _only_ if no exceptions were raised. Returns in `try` blocks may
exhibit confusing or unwanted behavior, such as being overridden by
control flow in `except` and `finally` blocks, or unintentionally
suppressing an exception.

### Example
```python
import logging

def reciprocal(n):
    try:
        rec = 1 / n
        print(f"reciprocal of {n} is {rec}")
        return rec
    except ZeroDivisionError:
        logging.exception("Exception occurred")
        raise
```

Use instead:
```python
import logging

def reciprocal(n):
    try:
        rec = 1 / n
    except ZeroDivisionError:
        logging.exception("Exception occurred")
        raise
    else:
        print(f"reciprocal of {n} is {rec}")
        return rec
```

---

## `TRY301` — `raise-within-try` (upstream: `tryceratops`)

### What it does
Checks for `raise` statements within `try` blocks. The only `raise`s
caught are those that throw exceptions caught by the `try` statement itself.

### Why is this bad?
Raising and catching exceptions within the same `try` block is redundant,
as the code can be refactored to avoid the `try` block entirely.

Alternatively, the `raise` can be moved within an inner function, making
the exception reusable across multiple call sites.

### Example
```python
def bar():
    pass

def foo():
    try:
        a = bar()
        if not a:
            raise ValueError
    except ValueError:
        raise
```

Use instead:
```python
def bar():
    raise ValueError

def foo():
    try:
        a = bar()  # refactored `bar` to raise `ValueError`
    except ValueError:
        raise
```

---

## `TRY401` — `redundant-exception-in-logging-message` (upstream: `tryceratops`)

### What it does
Checks for excessive logging of exception objects.

### Why is this bad?
When logging exceptions via `logging.exception`, the exception object
is logged automatically. Including the exception object in the log
message is redundant and can lead to excessive logging.

### Example
```python
try:
    ...
except ValueError as e:
    logger.exception(f"Found an error: {e}")
```

Use instead:
```python
try:
    ...
except ValueError:
    logger.exception("Found an error")
```

---

## `ASYNC109` — `async-function-with-timeout` (upstream: `flake8-async`)

### What it does
Checks for `async` function definitions with `timeout` parameters.

### Why is this bad?
Rather than implementing asynchronous timeout behavior manually, prefer
built-in timeout functionality, such as `asyncio.timeout`, `trio.fail_after`,
or `anyio.move_on_after`, among others.

This rule is highly opinionated to enforce a design pattern
called ["structured concurrency"] that allows for
`async` functions to be oblivious to timeouts,
instead letting callers to handle the logic with a context manager.

### Details

This rule attempts to detect which async framework your code is using
by analysing the imports in the file it's checking. If it sees an
`anyio` import in your code, it will assume `anyio` is your framework
of choice; if it sees a `trio` import, it will assume `trio`; if it
sees neither, it will assume `asyncio`. `asyncio.timeout` was added
in Python 3.11, so if `asyncio` is detected as the framework being used,
this rule will be ignored when your configured [`target-version`] is set
to less than Python 3.11.

For functions that wrap `asyncio.timeout`, `trio.fail_after` or
`anyio.move_on_after`, false positives from this rule can be avoided
by using a different parameter name.

This rule exempts methods decorated with [`@typing.override`][override].
Removing a parameter from a subclass method may cause type checkers to
complain about a violation of the Liskov Substitution Principle if it
means that the method now incompatibly overrides a method defined on a
superclass. Explicitly decorating an overriding method with `@override`
signals to Ruff that the method is intended to override a superclass
method and that a type checker will enforce that it does so; Ruff
therefore knows that it should not enforce this rule on such methods.

### Example

```python
async def long_running_task(timeout): ...

async def main():
    await long_running_task(timeout=2)
```

Use instead:

```python
async def long_running_task(): ...

async def main():
    async with asyncio.timeout(2):
        await long_running_task()
```

---

## `ASYNC210` — `blocking-http-call-in-async-function` (upstream: `flake8-async`)

### What it does
Checks that async functions do not contain blocking HTTP calls.

### Why is this bad?
Blocking an async function via a blocking HTTP call will block the entire
event loop, preventing it from executing other tasks while waiting for the
HTTP response, negating the benefits of asynchronous programming.

Instead of making a blocking HTTP call, use an asynchronous HTTP client
library such as `aiohttp` or `httpx`.

### Example
```python
import urllib

async def fetch():
    urllib.request.urlopen("https://example.com/foo/bar").read()
```

Use instead:
```python
import aiohttp

async def fetch():
    async with aiohttp.ClientSession() as session:
        async with session.get("https://example.com/foo/bar") as resp:
            ...
```

---

## `ASYNC230` — `blocking-open-call-in-async-function` (upstream: `flake8-async`)

### What it does
Checks that async functions do not open files with blocking methods like `open`.

### Why is this bad?
Blocking an async function via a blocking call will block the entire
event loop, preventing it from executing other tasks while waiting for the
call to complete, negating the benefits of asynchronous programming.

Instead of making a blocking call, use an equivalent asynchronous library
or function.

### Example
```python
async def foo():
    with open("bar.txt") as f:
        contents = f.read()
```

Use instead:
```python
import anyio

async def foo():
    async with await anyio.open_file("bar.txt") as f:
        contents = await f.read()
```

---

## `ASYNC251` — `blocking-sleep-in-async-function` (upstream: `flake8-async`)

### What it does
Checks that async functions do not call `time.sleep`.

### Why is this bad?
Blocking an async function via a `time.sleep` call will block the entire
event loop, preventing it from executing other tasks while waiting for the
`time.sleep`, negating the benefits of asynchronous programming.

Instead of `time.sleep`, use `asyncio.sleep`.

### Example
```python
import time

async def fetch():
    time.sleep(1)
```

Use instead:
```python
import asyncio

async def fetch():
    await asyncio.sleep(1)
```

---

## `PERF203` — `try-except-in-loop` (upstream: `Perflint`)

### What it does
Checks for uses of except handling via `try`-`except` within `for` and
`while` loops.

### Why is this bad?
Exception handling via `try`-`except` blocks incurs some performance
overhead, regardless of whether an exception is raised.

To optimize your code, two techniques are possible:
1. Refactor your code to put the entire loop into the `try`-`except` block,
   rather than wrapping each iteration in a separate `try`-`except` block.
2. Use "Look Before You Leap" idioms that attempt to avoid exceptions
   being raised in the first place, avoiding the need to use `try`-`except`
   blocks in the first place.

This rule is only enforced for Python versions prior to 3.11, which
introduced "zero-cost" exception handling. However, note that even on
Python 3.11 and newer, refactoring your code to avoid exception handling in
tight loops can provide a significant speedup in some cases, as zero-cost
exception handling is only zero-cost in the "happy path" where no exception
is raised in the `try`-`except` block.

As with all `perflint` rules, this is only intended as a
micro-optimization. In many cases, it will have a negligible impact on
performance.

### Example
```python
string_numbers: list[str] = ["1", "2", "three", "4", "5"]

# `try`/`except` that could be moved out of the loop:
int_numbers: list[int] = []
for num in string_numbers:
    try:
        int_numbers.append(int(num))
    except ValueError as e:
        print(f"Couldn't convert to integer: {e}")
        break

# `try`/`except` used when "look before you leap" idioms could be used:
number_names: dict[int, str] = {1: "one", 3: "three", 4: "four"}
for number in range(5):
    try:
        name = number_names[number]
    except KeyError:
        continue
    else:
        print(f"The name of {number} is {name}")
```

Use instead:
```python
string_numbers: list[str] = ["1", "2", "three", "4", "5"]

int_numbers: list[int] = []
try:
    for num in string_numbers:
        int_numbers.append(int(num))
except ValueError as e:
    print(f"Couldn't convert to integer: {e}")

number_names: dict[int, str] = {1: "one", 3: "three", 4: "four"}
for number in range(5):
    name = number_names.get(number)
    if name is not None:
        print(f"The name of {number} is {name}")
```

---

## `RUF006` — `asyncio-dangling-task` (upstream: `Ruff-specific rules`)

### What it does
Checks for `asyncio.create_task` and `asyncio.ensure_future` calls
that do not store a reference to the returned result.

### Why is this bad?
Per the `asyncio` documentation, the event loop only retains a weak
reference to tasks. If the task returned by `asyncio.create_task` and
`asyncio.ensure_future` is not stored in a variable, or a collection,
or otherwise referenced, it may be garbage collected at any time. This
can lead to unexpected and inconsistent behavior, as your tasks may or
may not run to completion.

### Example
```python
import asyncio

for i in range(10):
    # This creates a weak reference to the task, which may be garbage
    # collected at any time.
    asyncio.create_task(some_coro(param=i))
```

Use instead:
```python
import asyncio

background_tasks = set()

for i in range(10):
    task = asyncio.create_task(some_coro(param=i))

    # Add task to the set. This creates a strong reference.
    background_tasks.add(task)

    # To prevent keeping references to finished tasks forever,
    # make each task remove its own reference from the set after
    # completion:
    task.add_done_callback(background_tasks.discard)
```

Or, for Python 3.11 and later, use structured concurrency with
`asyncio.TaskGroup` when the tasks should be awaited as part of the current
operation:
```python
import asyncio

async def main() -> None:
    async with asyncio.TaskGroup() as tg:
        for i in range(10):
            tg.create_task(some_coro(param=i))
```

---

## `RUF012` — `mutable-class-default` (upstream: `Ruff-specific rules`)

### What it does
Checks for mutable default values in class attributes.

### Why is this bad?
Mutable default values share state across all instances of the class,
while not being obvious. This can lead to bugs when the attributes are
changed in one instance, as those changes will unexpectedly affect all
other instances.

Generally speaking, you probably want to avoid having mutable default
values in the class body at all; instead, these variables should usually
be initialized in `__init__`. However, other possible fixes for the issue
can include:
- Explicitly annotating the variable with [`typing.ClassVar`][ClassVar] to
  indicate that it is intended to be shared across all instances.
- Using an immutable data type (e.g. a tuple instead of a list)
  for the default value.

### Example

```python
class A:
    variable_1: list[int] = []
    variable_2: set[int] = set()
    variable_3: dict[str, int] = {}
```

Use instead:

```python
class A:
    def __init__(self) -> None:
        self.variable_1: list[int] = []
        self.variable_2: set[int] = set()
        self.variable_3: dict[str, int] = {}
```

Or:

```python
from typing import ClassVar

class A:
    variable_1: ClassVar[list[int]] = []
    variable_2: ClassVar[set[int]] = set()
    variable_3: ClassVar[dict[str, int]] = {}
```

Or:

```python
class A:
    variable_1: list[int] | None = None
    variable_2: set[int] | None = None
    variable_3: dict[str, int] | None = None
```

Or:

```python
from collections.abc import Sequence, Mapping, Set as AbstractSet
from types import MappingProxyType

class A:
    variable_1: Sequence[int] = ()
    variable_2: AbstractSet[int] = frozenset()
    variable_3: Mapping[str, int] = MappingProxyType({})
```

[ClassVar]: https://docs.python.org/3/library/typing.html#typing.ClassVar

---

## `RUF013` — `implicit-optional` (upstream: `Ruff-specific rules`)

### What it does
Checks for the use of implicit `Optional` in type annotations when the
default parameter value is `None`.

If [`lint.future-annotations`] is set to `true`, `from __future__ import
annotations` will be added if doing so would allow using the `|` operator on
a Python version before 3.10.

### Why is this bad?
Implicit `Optional` is prohibited by [PEP 484]. It is confusing and
inconsistent with the rest of the type system.

It's recommended to use `Optional[T]` instead. For Python 3.10 and later,
you can also use `T | None`.

### Example
```python
def foo(arg: int = None):
    pass
```

Use instead:
```python
from typing import Optional

def foo(arg: Optional[int] = None):
    pass
```

Or, for Python 3.10 and later:
```python
def foo(arg: int | None = None):
    pass
```

If you want to use the `|` operator in Python 3.9 and earlier, you can
use future imports:
```python
from __future__ import annotations

def foo(arg: int | None = None):
    pass
```

### Limitations

Type aliases and other user-defined types are not supported and could
result in false negatives. For example, the following code will not be
flagged:

```python
Text = str | bytes

class Custom: ...

def foo(text_arg: Text = None, custom_arg: Custom = None):
    pass
```
