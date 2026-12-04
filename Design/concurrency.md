# Concurrency

Threads, locks, async, the LeetCode concurrency set and thread-safe design problems.

## Contents

- [Concurrency: what gets asked](#concurrency-what-gets-asked)
- [Concurrency concepts](#concurrency-concepts)
  - [Processes, threads, coroutines, and the GIL](#processes-threads-coroutines-and-the-gil)
  - [Kernel threads, green threads and virtual threads](#kernel-threads-green-threads-and-virtual-threads)
  - [Race conditions and critical sections](#race-conditions-and-critical-sections)
  - [Synchronization primitives](#synchronization-primitives)
  - [Deadlock, livelock, starvation](#deadlock-livelock-starvation)
  - [Pessimistic vs optimistic concurrency](#pessimistic-vs-optimistic-concurrency)
  - [Thread pools and futures](#thread-pools-and-futures)
  - [asyncio concurrency](#asyncio-concurrency)
  - [Python ↔ Java cheat sheet](#python--java-cheat-sheet)
  - [Java concurrency utilities interviewers ask about](#java-concurrency-utilities-interviewers-ask-about)
  - [Thread lifecycle, daemon threads, thread-local state](#thread-lifecycle-daemon-threads-thread-local-state)
  - [Memory model, atomic operations, CAS, lock-free](#memory-model-atomic-operations-cas-lock-free)
  - [Multiprocessing in Python](#multiprocessing-in-python)
  - [asyncio in depth](#asyncio-in-depth)
  - [Common concurrency bugs (checklist)](#common-concurrency-bugs-checklist)
  - [Testing and debugging concurrent code](#testing-and-debugging-concurrent-code)
- [Problem: LC 1114 — Print in Order](#problem-lc-1114--print-in-order)
- [Problem: LC 1115 — Print FooBar Alternately](#problem-lc-1115--print-foobar-alternately)
- [Problem: LC 1116 — Print Zero Even Odd](#problem-lc-1116--print-zero-even-odd)
- [Problem: LC 1117 — Building H2O](#problem-lc-1117--building-h2o)
- [Problem: LC 1188 — Design Bounded Blocking Queue](#problem-lc-1188--design-bounded-blocking-queue)
- [Problem: LC 1195 — Fizz Buzz Multithreaded](#problem-lc-1195--fizz-buzz-multithreaded)
- [Problem: LC 1226 — The Dining Philosophers](#problem-lc-1226--the-dining-philosophers)
- [Problem: LC 1242 — Web Crawler Multithreaded](#problem-lc-1242--web-crawler-multithreaded)
- [Problem: Print 1 to N with K threads in turn](#problem-print-1-to-n-with-k-threads-in-turn)
- [Problem: Thread-safe singleton](#problem-thread-safe-singleton)
- [Problem: Bounded blocking queue / producer-consumer](#problem-bounded-blocking-queue--producer-consumer)
- [Problem: Thread-safe LRU cache](#problem-thread-safe-lru-cache)
- [Problem: Thread-safe rate limiter](#problem-thread-safe-rate-limiter)
- [Problem: Thread pool from scratch](#problem-thread-pool-from-scratch)
- [Problem: Delayed task scheduler](#problem-delayed-task-scheduler)
- [Problem: Connection pool](#problem-connection-pool)
- [Problem: In-memory pub-sub with concurrent subscribers](#problem-in-memory-pub-sub-with-concurrent-subscribers)
- [Problem: Hit counter (concurrent)](#problem-hit-counter-concurrent)
- [Problem: Bank transfer without deadlock](#problem-bank-transfer-without-deadlock)
- [Problem: Read-write lock from scratch](#problem-read-write-lock-from-scratch)
- [Problem: Movie ticket booking (BookMyShow)](#problem-movie-ticket-booking-bookmyshow)
- [Problem: Wallet / payment service](#problem-wallet--payment-service)
- [Concurrency interview Q&A](#concurrency-interview-qa)

---

## Concurrency: what gets asked

Threads, locks and async inside one process: what LLD and machine-coding rounds ask when they say *"now make it thread-safe"*. Coordination **across** processes and servers (DB locks, distributed locks, idempotency, server concurrency models) is in the HLD guide: [How servers handle concurrent requests](networking.md#how-servers-handle-concurrent-requests) and [Coordinating concurrent work across servers](distributed-systems.md#coordinating-concurrent-work-across-servers).

- **Standalone concurrency round:** rare (some fintech/infra teams, Uber, Microsoft teams, Indian product companies).
- **Much more common:** inside an LLD/machine-coding round → *"Now make it thread-safe"* or *"What if two users book the same seat?"*
- **Inside HLD:** the same race, but across servers → DB conditional updates, distributed locks, idempotency.
- **Language questions:** GIL, `threading` vs `multiprocessing` vs `asyncio` (Python); `synchronized`/`volatile`/`ConcurrentHashMap` (Java).

**SDE2 bar:** spot the race, name the invariant, pick the right primitive, keep critical sections small, avoid deadlock, and know where in-process locks stop working (multiple processes/servers).


## Concurrency concepts

### Processes, threads, coroutines, and the GIL

| | Process | Thread | Coroutine (asyncio) |
|---|---|---|---|
| Memory | Separate | Shared within a process | Shared, single thread |
| Switch | OS, expensive | OS, cheaper | Only at `await` (cooperative) |
| Parallel CPU work in CPython | **Yes** | No (GIL) | No |
| Good for | CPU-bound work | Blocking I/O, simple concurrency | Lots of I/O waits (HTTP, DB) |
| Communication | Queues, pipes, shared memory | Shared objects + locks | Shared objects (fewer races, not zero) |

**Concurrency vs parallelism:** concurrency = tasks make progress in overlapping time (can be one core). Parallelism = tasks run at the same instant on different cores.

**GIL (Global Interpreter Lock), standard CPython:**
- Only one thread executes Python bytecode at a time.
- Released during blocking I/O and by many C extensions (NumPy) → threads still help for I/O.
- CPU-bound pure Python → use `multiprocessing` / `ProcessPoolExecutor`.
- **The GIL does NOT make your code thread-safe.** A thread can be switched out between bytecodes, so `counter += 1` (load, add, store) can lose updates.
- Python 3.13+ has an optional free-threaded build (no GIL); shared-state rules matter even more there.

### Kernel threads, green threads and virtual threads

*Comes up as "what's a goroutine?" or "what are Java virtual threads?" — usually in Java/Go-heavy companies.*

Who schedules a "thread" decides how cheap it is:

| Model | Scheduled by | Cost per thread | Examples |
|---|---|---|---|
| **1:1 kernel threads** | The OS | ~1 MB stack reserved, a kernel object, µs-level switches | pthreads, Java platform threads, Python `threading` |
| **N:1 green threads** | The language runtime, on one OS thread | Tiny | Early Java (1.1), Python `asyncio` tasks (cooperative) |
| **M:N** | Runtime multiplexes many user threads onto a few OS threads | A few KB | Go goroutines, Java virtual threads, Erlang processes |

- **Goroutines** start with a small stack that grows as needed; the Go runtime parks a goroutine when it blocks on a channel or network I/O and runs another on the same OS thread. A server can run hundreds of thousands of them.
- **Java virtual threads** (Project Loom, standard since Java 21 in 2023) work the same way: a virtual thread runs on a "carrier" platform thread, and blocking I/O unmounts it so the carrier can run another. You write plain blocking code, and get the scalability of async code. One historical gotcha: blocking inside a `synchronized` block used to **pin** the virtual thread to its carrier; Java 24 removed most of that pinning.
- **Python asyncio** gives similar scalability for I/O, but switching happens only at `await`, and everything runs on one OS thread — a CPU-heavy function stalls all tasks ([asyncio concurrency](#asyncio-concurrency)).

In short: M:N threads make "one thread per request" cheap again, but they don't make CPU work faster, and locks still behave like locks.

### Race conditions and critical sections

**Race condition:** the result depends on timing between threads.

**Two shapes you must recognize instantly:**
1. **Read-modify-write:** `x = x + 1`, `balance -= amount`.
2. **Check-then-act:** `if seat.free: seat.book()`, `if key not in cache: cache[key] = load()`.

**Critical section:** code that must run by one thread at a time to keep an **invariant** true. Protect the *whole* check+act, not each line separately.

```python
from threading import Lock, Thread

class Counter:
    def __init__(self):
        self.value = 0
        self._lock = Lock()

    def increment_unsafe(self):
        self.value += 1                 # load, add, store: can interleave

    def increment(self):
        with self._lock:                # whole read-modify-write is atomic
            self.value += 1

c = Counter()
threads = [Thread(target=lambda: [c.increment() for _ in range(10_000)]) for _ in range(8)]
for t in threads: t.start()
for t in threads: t.join()
assert c.value == 80_000
```

**Visibility:** in Java, a write by one thread may not be seen by another without synchronization (`volatile`, locks). In CPython, the GIL makes visibility a non-issue in practice, but atomicity is still your job.

**Thread-safe collections aren't enough for compound actions:**
```
# Java: two safe calls, still a race
if (!map.containsKey(k)) map.put(k, v);   // ✗
map.putIfAbsent(k, v);                     // ✓ atomic
map.computeIfAbsent(k, key -> load(key));  // ✓ atomic
```
Python: `dict.setdefault(k, v)` is atomic for builtin dicts under the GIL, but `if k not in d: d[k] = expensive()` is not.

### Synchronization primitives

| Primitive | Python | What it does | Use for |
|---|---|---|---|
| Mutex | `threading.Lock` | One holder at a time | Protect shared state |
| Reentrant lock | `threading.RLock` | Same thread can re-acquire | Nested calls that take the same lock |
| Condition variable | `threading.Condition` | Wait until a predicate is true; others `notify` | Blocking queues, "wait for state" |
| Semaphore | `threading.Semaphore(n)` | Up to n holders | Limit concurrency (pools, rate of calls) |
| Bounded semaphore | `BoundedSemaphore` | Same, errors on extra release | Catch release bugs |
| Event | `threading.Event` | One-time flag; `wait()` until `set()` | Start signals, "first step done" |
| Barrier | `threading.Barrier(n)` | n threads wait until all arrive | Phases, H2O problem |
| Countdown latch | (Event + counter, or `Barrier`) | Wait until N things finish | Wait for N workers to be ready |
| Queue | `queue.Queue(maxsize)` | Thread-safe FIFO with blocking put/get | Producer-consumer |
| Atomic / CAS | No general one in Python; Java `AtomicInteger` | Lock-free single-variable updates | Counters, flags |
| Thread-local | `threading.local()` | Per-thread variable | Per-thread DB connection, request context |

**Condition variable rules (most common bug source):**
- Always wait **in a loop** on the predicate (`while not ready: cv.wait()` or `cv.wait_for(pred)`) — wakeups can be spurious, and another thread may have consumed the item first.
- Change the state **and** `notify` while holding the lock.
- `notify()` wakes one waiter; `notify_all()` wakes all (use it when waiters wait for different predicates).

### Deadlock, livelock, starvation

**Deadlock:** threads wait for each other forever. Needs all 4 **Coffman conditions**:
1. Mutual exclusion (resources held exclusively)
2. Hold and wait (hold one, wait for another)
3. No preemption (can't take a lock away)
4. Circular wait (A waits for B, B waits for A)

**Break any one to prevent it:**
- **Lock ordering** (breaks circular wait) — always acquire locks in a global order, e.g., by account ID. **The standard answer.**
- **Try-lock with timeout** (breaks hold-and-wait): `lock.acquire(timeout=0.1)`; on failure release everything, back off with jitter, retry.
- **One coarser lock** (fewer locks = fewer cycles).
- Don't call unknown code (callbacks, I/O) while holding a lock.

**Livelock:** threads keep reacting to each other and make no progress (both back off and retry in sync). Fix: **randomized** backoff.

**Starvation:** a thread never gets a turn (e.g., writers starve under a stream of readers). Fix: fairness — writer preference, FIFO queues.

### Pessimistic vs optimistic concurrency

| | Pessimistic | Optimistic |
|---|---|---|
| Idea | Lock first, then work | Work, then commit only if nothing changed |
| In code | `with lock:` | Version check / compare-and-set, retry on conflict |
| In DB | `SELECT ... FOR UPDATE` | `UPDATE t SET ..., version = version + 1 WHERE id = ? AND version = ?` |
| Best when | Conflicts are frequent | Conflicts are rare (most web apps) |
| Cost | Waiting, deadlock risk | Retries under contention |

Atomic conditional update (no read first) — often the best of both:
```sql
UPDATE seats SET status = 'BOOKED', booking_id = :b
WHERE show_id = :s AND seat_id = :seat AND status = 'AVAILABLE';
-- 1 row updated → you won; 0 rows → someone else did
```

### Thread pools and futures

- Creating a thread per task is expensive and unbounded → use a **pool**: N worker threads pull tasks from a queue.
- `concurrent.futures.ThreadPoolExecutor` (I/O) / `ProcessPoolExecutor` (CPU).
- `submit()` returns a **Future**: `result(timeout)`, `exception()`, `cancel()`, `add_done_callback()`.
- `as_completed(futures)` yields futures as they finish; `wait(..., FIRST_COMPLETED)` for event loops over results.
- Size: I/O-bound → more threads than cores (bounded by downstream limits); CPU-bound → ≈ number of cores (processes).
- **Bound the queue** too, or a burst of tasks will use unbounded memory (backpressure).

### asyncio concurrency

Async web frameworks (FastAPI, aiohttp, Node.js) all work this way, so expect questions on it.
- One thread, one event loop; tasks switch **only at `await`**.
- No race between two lines with no `await` between them. **But** a check, then an `await`, then an act is a race:
  ```
  if key not in cache:              # task A checks
      cache[key] = await fetch(key) # A suspends; task B also sees "not in cache" → duplicate fetch
  ```
- Primitives: `asyncio.Lock`, `asyncio.Semaphore` (limit concurrent outbound calls), `asyncio.Event`, `asyncio.Queue`, `asyncio.gather`, `asyncio.wait_for` (timeout), `asyncio.TaskGroup` (3.11+).
- **Never block the loop:** `time.sleep`, `requests.get`, CPU-heavy work → use async libraries or `await asyncio.to_thread(fn)`.

```python
import asyncio

async def main():
    limit = asyncio.Semaphore(3)            # at most 3 concurrent "downstream calls"
    in_flight = peak = 0
    inflight_lock = asyncio.Lock()          # not strictly needed here; shows the API
    cache, cache_lock = {}, asyncio.Lock()
    fetches = 0

    async def call(i):
        nonlocal in_flight, peak
        async with limit:
            async with inflight_lock:
                in_flight += 1
                peak = max(peak, in_flight)
            await asyncio.sleep(0.01)
            async with inflight_lock:
                in_flight -= 1
        return i

    async def get(key):
        nonlocal fetches
        async with cache_lock:              # check + fetch + store as one unit
            if key not in cache:
                fetches += 1
                await asyncio.sleep(0.01)
                cache[key] = key.upper()
            return cache[key]

    results = await asyncio.gather(*(call(i) for i in range(10)))
    assert results == list(range(10)) and peak == 3
    assert await asyncio.gather(*(get("a") for _ in range(5))) == ["A"] * 5
    assert fetches == 1

asyncio.run(main())
```

Per-key single-flight (lock per key instead of one global lock) is the production version of `get`.

### Python ↔ Java cheat sheet

| Concept | Python | Java |
|---|---|---|
| Mutex | `Lock`, `with lock:` | `synchronized`, `ReentrantLock` |
| Reentrant | `RLock` | `synchronized` / `ReentrantLock` (both reentrant) |
| Wait/notify | `Condition.wait/notify` | `Object.wait/notify`, `Condition.await/signal` |
| Semaphore | `Semaphore` | `Semaphore` |
| Read-write lock | none built in (see [Problem: Read-write lock from scratch](#problem-read-write-lock-from-scratch)) | `ReentrantReadWriteLock`, `StampedLock` |
| Latch / barrier | `Event`, `Barrier` | `CountDownLatch`, `CyclicBarrier` |
| Blocking queue | `queue.Queue` | `ArrayBlockingQueue`, `LinkedBlockingQueue` |
| Concurrent map | `dict` + lock | `ConcurrentHashMap` (fine-grained, lock-free reads) |
| Atomic counter | lock or `itertools.count()` | `AtomicInteger`, `LongAdder` |
| Visibility | GIL (practically) | `volatile`, happens-before |
| Pool | `ThreadPoolExecutor` | `ExecutorService` |
| Future | `concurrent.futures.Future` | `Future`, `CompletableFuture` |

### Java concurrency utilities interviewers ask about

*Common in Java-language rounds; the ideas transfer to any language.*

**`ConcurrentHashMap`** — a thread-safe map without one global lock.
- Java 8+: reads take no lock. Inserting into an **empty** bucket uses a single CAS; updating a non-empty bucket locks **only that bucket**. Buckets with many collisions turn into small balanced trees.
- `size()` uses striped counters, so it's an estimate while writes are in flight.
- Use `computeIfAbsent(key, k -> new Value())` for "create if missing" — it's atomic. `if (!map.containsKey(k)) map.put(k, v)` is a race.
- (Java 7 used "segments": a fixed number of locks, each guarding part of the table — the lock-striping idea.)

**`CompletableFuture`** — composing async results.
- `supplyAsync(task)` → `thenApply` (transform), `thenCompose` (chain another async call), `thenCombine` (join two), `allOf` (wait for many), `exceptionally` / `handle` (errors).
- Gotcha: without an explicit executor it runs on `ForkJoinPool.commonPool()`, which is sized for CPU work. Blocking I/O there starves everything else in the JVM using that pool → pass your own executor for I/O.

**Coordination helpers**

| Tool | What it does | Typical use |
|---|---|---|
| `CountDownLatch(n)` | Threads wait until `countDown()` has been called n times; **one-shot** | "Start serving when all 3 dependencies are ready" |
| `CyclicBarrier(n)` | n threads wait for each other, then all continue; **reusable**, optional action per round | Simulation steps, parallel phases |
| `Semaphore(n)` | At most n holders at once | Limit concurrent calls to a downstream service |
| `Phaser` | A barrier where parties can join and leave | Dynamic phased work |

**Counters:** `volatile` gives visibility but `count++` is still a race; `AtomicInteger` uses CAS (fine at low contention); `LongAdder` spreads increments over cells and sums on read (much faster when many threads increment the same counter — the sharded-counter idea from [Problem: Distributed counter (likes, views)](hld-problems.md#problem-distributed-counter-likes-views)).

**`ReentrantLock` vs `synchronized`:** both are reentrant mutexes. `ReentrantLock` adds `tryLock(timeout)` (avoid deadlock by giving up), optional fairness, and several `Condition`s per lock (like the two conditions in a bounded queue).

The same tools in Python — a latch built from a condition, and `threading.Barrier` as the cyclic barrier:

```python
from threading import Barrier, Condition, Thread

class CountDownLatch:
    def __init__(self, count: int):
        self._count, self._cond = count, Condition()

    def count_down(self) -> None:
        with self._cond:
            self._count -= 1
            if self._count <= 0:
                self._cond.notify_all()

    def wait(self, timeout: float | None = None) -> bool:
        with self._cond:
            return self._cond.wait_for(lambda: self._count <= 0, timeout)

ready, latch = [], CountDownLatch(3)
for name in ("db", "cache", "queue"):
    Thread(target=lambda n=name: (ready.append(n), latch.count_down())).start()
assert latch.wait(2) and sorted(ready) == ["cache", "db", "queue"]

rounds = []
barrier = Barrier(3, action=lambda: rounds.append("step done"))   # like CyclicBarrier
workers = [Thread(target=lambda: [barrier.wait() for _ in range(2)]) for _ in range(3)]
for w in workers: w.start()
for w in workers: w.join(2)
# reused for two rounds
assert rounds == ["step done", "step done"]
```

### Thread lifecycle, daemon threads, thread-local state

- **Lifecycle:** new → runnable → running → blocked/waiting (lock, I/O, `wait`, `sleep`) → terminated.
- `start()` begins execution; `join(timeout)` waits for it to finish. Always join (or have a shutdown path) — leaked threads hold resources.
- **Daemon threads** are killed abruptly when the program exits (once only daemon threads are left) — no cleanup, no `finally`. Use for best-effort background work only; for anything that must finish (flushing logs, committing work) use a non-daemon thread + explicit shutdown.
- **Context switch:** the OS saves one thread's registers/stack pointer and loads another's. Costs microseconds plus cache misses → thousands of busy threads waste CPU on switching. That's why pools are bounded and why event loops scale to many more connections.
- **Thread stack memory:** each OS thread reserves stack memory (often MBs of virtual memory) → 10K threads is heavy; 10K asyncio tasks is cheap.
- **Thread-local storage:** `threading.local()` gives each thread its own copy of a variable (per-thread DB connection, request context). In asyncio use `contextvars` (task-local).
- **Exceptions in threads** don't propagate to the caller — they're printed and the thread dies. Use `Future`s (executor) to get exceptions back, or `threading.excepthook`.

```python
import threading
from concurrent.futures import ThreadPoolExecutor

local = threading.local()
seen = []
seen_lock = threading.Lock()

def handle(request_id):
    local.request_id = request_id               # visible only in this thread
    work()

def work():
    with seen_lock:
        seen.append((threading.current_thread().name, local.request_id))

threads = [threading.Thread(target=handle, args=(i,), name=f"t{i}") for i in range(3)]
for t in threads: t.start()
for t in threads: t.join()
assert sorted(seen) == [("t0", 0), ("t1", 1), ("t2", 2)]

with ThreadPoolExecutor(2) as pool:
    fut = pool.submit(lambda: 1 / 0)
    # exceptions come back via the Future
    assert isinstance(fut.exception(), ZeroDivisionError)
```

### Memory model, atomic operations, CAS, lock-free

**Three properties a correct concurrent program needs**
- **Atomicity:** an operation happens all at once or not at all from other threads' view.
- **Visibility:** a write by one thread becomes visible to others.
- **Ordering:** compilers and CPUs may reorder instructions; synchronization prevents harmful reordering.

**Java memory model (asked in Java-heavy interviews)**
- **Happens-before:** if action A happens-before B, B sees A's effects. Established by: unlocking a monitor → later locking it; writing a `volatile` → later reading it; `Thread.start()`; `Thread.join()`.
- `volatile`: visibility + ordering for one variable, **not** atomicity of compound operations (`count++` on a volatile still races).
- `synchronized`/locks: atomicity + visibility.
- Double-checked locking needs the instance field to be `volatile`, otherwise another thread can see a partially constructed object.

**Compare-and-swap (CAS)**
- CPU instruction: "set X to new **only if** X still equals expected; tell me if it worked". The basis of `AtomicInteger`, `ConcurrentHashMap`, lock-free queues.
- Retry loop: read → compute → CAS → if it failed (someone changed it), retry.
- **ABA problem:** value goes A → B → A; CAS thinks nothing changed. Fix with a version/stamp (`AtomicStampedReference`).
- **Lock-free** = some thread always makes progress (no blocking on locks). Hard to write correctly; in interviews, know the idea and use library structures.
- Under heavy contention, CAS loops spin and waste CPU; `LongAdder` (striped counters) beats `AtomicLong` for hot counters.

**Spinlock vs blocking lock**
- Spinlock: busy-waits in a loop — good only for very short critical sections on multi-core (no context switch).
- Blocking lock (mutex): the thread sleeps and the OS wakes it — better for longer waits.

**False sharing (bonus):** two threads updating different variables that sit on the same CPU cache line keep invalidating each other's cache → slow. Fix with padding (Java `@Contended`).

**CAS in Python terms** — there's no user-level CAS, but the *pattern* (optimistic retry on a version) is common in DBs and caches:

```python
from threading import Lock, Thread

class VersionedCell:
    """Simulates compare-and-set with a version. The lock stands in for the hardware's atomic instruction."""
    def __init__(self, value):
        self._value, self._version, self._lock = value, 0, Lock()

    def read(self):
        with self._lock:
            return self._value, self._version

    def compare_and_set(self, expected_version, new_value) -> bool:
        with self._lock:
            if self._version != expected_version:
                return False
            self._value, self._version = new_value, self._version + 1
            return True

def increment(cell: VersionedCell):
    while True:                                   # optimistic retry loop
        value, version = cell.read()
        if cell.compare_and_set(version, value + 1):
            return

cell = VersionedCell(0)
ts = [Thread(target=lambda: [increment(cell) for _ in range(1000)]) for _ in range(4)]
for t in ts: t.start()
for t in ts: t.join()
assert cell.read() == (4000, 4000)
```

### Multiprocessing in Python

- Each process has its **own interpreter and GIL** → real parallelism for CPU-bound Python.
- Costs: process startup, memory per process, and **pickling** arguments/results to send them between processes (large data → expensive). Send small inputs; let workers load big data themselves; use `chunksize` for many small tasks.
- **Start methods:** `fork` (copy of the parent, fast; unsafe with threads), `spawn` (fresh interpreter; default on macOS/Windows; requires the `if __name__ == "__main__":` guard and picklable top-level functions), `forkserver`.
- Sharing state: prefer message passing (`multiprocessing.Queue`, return values). Shared memory exists (`Value`, `Array`, `shared_memory`) — needs its own locks. `Manager` objects are proxies (slow, simple).
- `ProcessPoolExecutor` mirrors `ThreadPoolExecutor` → easy switch between I/O-bound and CPU-bound work.

```python
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import Process, Value

def is_prime(n: int) -> bool:
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True

def add_many(counter, times):
    for _ in range(times):
        with counter.get_lock():                  # shared memory needs a lock too
            counter.value += 1

if __name__ == "__main__":                        # required with the spawn start method
    nums = list(range(10_000, 10_200))
    with ProcessPoolExecutor(max_workers=4) as ex:
        flags = list(ex.map(is_prime, nums, chunksize=50))
    assert sum(flags) == sum(is_prime(n) for n in nums)

    counter = Value("i", 0)
    procs = [Process(target=add_many, args=(counter, 500)) for _ in range(4)]
    for p in procs: p.start()
    for p in procs: p.join()
    assert counter.value == 2000
```

### asyncio in depth

**Model:** one thread runs an **event loop**. Coroutines (`async def`) run until they hit an `await` on something not ready (network, sleep, queue), then yield control so the loop runs another ready task. Thousands of concurrent I/O operations on one thread.

**Key pieces**
- `asyncio.run(main())` — create the loop, run, close.
- `asyncio.create_task(coro)` — schedule concurrently (keep a reference, or use a TaskGroup).
- `await asyncio.gather(*coros)` — run concurrently, collect results (first exception propagates unless `return_exceptions=True`).
- `asyncio.TaskGroup()` (3.11+) — structured concurrency: if one task fails, the others are cancelled and the error propagates.
- **Timeouts:** `asyncio.timeout(seconds)` (3.11+) or `asyncio.wait_for(coro, timeout)`.
- **Cancellation:** `task.cancel()` raises `CancelledError` inside the task at its next `await`; clean up in `finally`; don't swallow `CancelledError`.
- **Blocking code:** `time.sleep`, `requests`, heavy CPU → freezes the whole loop. Use async libraries, `await asyncio.to_thread(fn)`, or a process pool.
- **Backpressure:** `asyncio.Queue(maxsize)`; `asyncio.Semaphore(n)` to cap concurrent outbound calls.
- **Races still exist** across `await` points (check → await → act).

```python
import asyncio
import time

async def fetch(i: int, delay: float) -> int:
    await asyncio.sleep(delay)                      # stands in for a network call
    return i

async def producer_consumer() -> list[int]:
    q: asyncio.Queue = asyncio.Queue(maxsize=5)     # bounded → producer waits when full
    out = []

    async def producer():
        for i in range(20):
            await q.put(i)
        for _ in range(3):
            await q.put(None)                       # one stop signal per consumer

    async def consumer():
        while (item := await q.get()) is not None:
            await asyncio.sleep(0.001)
            out.append(item)

    # all tasks finish (or all cancelled) here
    async with asyncio.TaskGroup() as tg:
        tg.create_task(producer())
        for _ in range(3):
            tg.create_task(consumer())
    return sorted(out)

async def main():
    start = time.perf_counter()
    results = await asyncio.gather(*(fetch(i, 0.05) for i in range(10)))
    # concurrent, not 0.5 s
    assert results == list(range(10)) and time.perf_counter() - start < 0.3

    try:
        async with asyncio.timeout(0.05):
            await fetch(1, 1.0)
        assert False
    except TimeoutError:
        pass

    cleaned = []
    async def worker():
        try:
            await asyncio.sleep(10)
        finally:
            cleaned.append("closed")                # runs on cancellation
    task = asyncio.create_task(worker())
    await asyncio.sleep(0)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    assert cleaned == ["closed"]

    # off the event loop
    blocking_result = await asyncio.to_thread(lambda: sum(range(1000)))
    assert blocking_result == 499500
    assert await producer_consumer() == list(range(20))

asyncio.run(main())
```

### Common concurrency bugs (checklist)

| Bug | Smell | Fix |
|---|---|---|
| Lost update | `x = read(); write(x + 1)` without a lock | Lock, atomic op, or conditional update |
| Check-then-act | `if free: take()` | Make check + act one atomic step |
| Partial update on failure | Mutating step 1, exception at step 2 | Validate first, commit last; or rollback |
| Deadlock | Two locks taken in different orders | Global lock order; timeouts |
| Holding a lock during I/O | Network call inside `with lock:` | Copy what you need, release, then do I/O |
| Calling callbacks under a lock | Listener re-enters and takes the same lock | Snapshot listeners, call outside the lock |
| Missed wakeup | `if not ready: cv.wait()` | `while not ready` / `wait_for(pred)` |
| Unbounded queue | Memory grows under load | Bounded queue + backpressure policy |
| Leaked resources | Exception skips `release()` | `with` / `try-finally` / context managers |
| Thread dies silently | Exception in a thread | Futures, `excepthook`, supervision |
| Blocking the event loop | Sync I/O in `async def` | Async libraries, `to_thread` |
| Per-process lock in a multi-worker app | Works locally, fails in prod | Shared coordination (DB/Redis) |

### Testing and debugging concurrent code

- **Maximize overlap:** start threads behind a `Barrier` so they hit the critical section together.
- **Assert invariants,** not exact interleavings: totals conserved, no double booking, counts match.
- **Repeat** many iterations; run the test in a loop in CI.
- **Detect deadlocks:** `join(timeout)` then assert `not t.is_alive()`; dump all stacks with `faulthandler.dump_traceback_later(10)` or `py-spy dump --pid`.
- **Deterministic logic:** inject clocks and keep the core logic single-threaded and testable; add threads at the edges.
- **Tools:** Java `jstack` / thread dumps, ThreadSanitizer for C/C++/Go (`-race` in Go), lock contention profilers.


## Problem: LC 1114 — Print in Order

**How often asked:** occasional · **Builds on:** [Synchronization primitives](#synchronization-primitives)

Three threads call `first`, `second`, `third` in any order; output must be first, second, third.

**Idea:** two `Event`s as "step done" signals.

```python
from threading import Event, Thread

class Foo:
    def __init__(self):
        self._first_done = Event()
        self._second_done = Event()

    def first(self, printFirst):
        printFirst()
        self._first_done.set()

    def second(self, printSecond):
        self._first_done.wait()
        printSecond()
        self._second_done.set()

    def third(self, printThird):
        self._second_done.wait()
        printThird()

out = []
foo = Foo()
threads = [Thread(target=foo.third, args=(lambda: out.append("third"),)),
           Thread(target=foo.second, args=(lambda: out.append("second"),)),
           Thread(target=foo.first, args=(lambda: out.append("first"),))]
for t in threads: t.start()
for t in threads: t.join(2)
assert out == ["first", "second", "third"]
```


## Problem: LC 1115 — Print FooBar Alternately

**How often asked:** occasional · **Builds on:** [Synchronization primitives](#synchronization-primitives)

**Idea:** two semaphores passing a "turn" back and forth. `foo` starts with 1 permit, `bar` with 0.

```python
from threading import Semaphore, Thread

class FooBar:
    def __init__(self, n):
        self.n = n
        self._foo, self._bar = Semaphore(1), Semaphore(0)

    def foo(self, printFoo):
        for _ in range(self.n):
            self._foo.acquire()
            printFoo()
            self._bar.release()

    def bar(self, printBar):
        for _ in range(self.n):
            self._bar.acquire()
            printBar()
            self._foo.release()

out = []
fb = FooBar(5)
ts = [Thread(target=fb.bar, args=(lambda: out.append("bar"),)),
      Thread(target=fb.foo, args=(lambda: out.append("foo"),))]
for t in ts: t.start()
for t in ts: t.join(2)
assert "".join(out) == "foobar" * 5
```


## Problem: LC 1116 — Print Zero Even Odd

**How often asked:** occasional · **Builds on:** [Synchronization primitives](#synchronization-primitives)

Output `0102030405...` with three threads (zero, even, odd).

**Idea:** `zero` prints 0 then hands the turn to `odd` or `even` depending on the next number; they hand it back to `zero`.

```python
from threading import Semaphore, Thread

class ZeroEvenOdd:
    def __init__(self, n):
        self.n = n
        self._zero, self._odd, self._even = Semaphore(1), Semaphore(0), Semaphore(0)

    def zero(self, printNumber):
        for i in range(1, self.n + 1):
            self._zero.acquire()
            printNumber(0)
            (self._odd if i % 2 else self._even).release()

    def even(self, printNumber):
        for i in range(2, self.n + 1, 2):
            self._even.acquire()
            printNumber(i)
            self._zero.release()

    def odd(self, printNumber):
        for i in range(1, self.n + 1, 2):
            self._odd.acquire()
            printNumber(i)
            self._zero.release()

out = []
z = ZeroEvenOdd(5)
ts = [Thread(target=getattr(z, m), args=(lambda x: out.append(str(x)),)) for m in ("even", "odd", "zero")]
for t in ts: t.start()
for t in ts: t.join(2)
assert "".join(out) == "0102030405"
```


## Problem: LC 1117 — Building H2O

**How often asked:** occasional · **Builds on:** [Synchronization primitives](#synchronization-primitives)

Hydrogen and oxygen threads arrive in any order; they must leave in groups of exactly 2 H + 1 O.

**Idea:** semaphores admit at most 2 H and 1 O into the "current molecule"; a `Barrier(3)` makes the three wait for each other. Permits are released only after they've left, so the next molecule can't mix in.

```python
from threading import Barrier, Semaphore, Thread

class H2O:
    def __init__(self):
        self._h, self._o = Semaphore(2), Semaphore(1)
        self._barrier = Barrier(3)

    def hydrogen(self, releaseHydrogen):
        with self._h:
            self._barrier.wait()
            releaseHydrogen()

    def oxygen(self, releaseOxygen):
        with self._o:
            self._barrier.wait()
            releaseOxygen()

out = []
h2o = H2O()
water = "OOHHHHHHO"   # 3 molecules' worth, arbitrary arrival order
ts = [Thread(target=h2o.hydrogen if c == "H" else h2o.oxygen,
             args=(lambda c=c: out.append(c),)) for c in water]
for t in ts: t.start()
for t in ts: t.join(2)
groups = ["".join(sorted(out[i:i + 3])) for i in range(0, len(out), 3)]
assert groups == ["HHO"] * 3
```


## Problem: LC 1188 — Design Bounded Blocking Queue

**How often asked:** occasional · **Builds on:** [Problem: Bounded blocking queue / producer-consumer](#problem-bounded-blocking-queue--producer-consumer)

`enqueue` blocks when full, `dequeue` blocks when empty, `size()` returns the count.

This is exactly the queue built and tested in [Problem: Bounded blocking queue / producer-consumer](#problem-bounded-blocking-queue--producer-consumer): one lock and two conditions (`not_full`, `not_empty`), waiting in a loop on the condition. To submit it on LeetCode, rename `put` → `enqueue` and `get` → `dequeue`, add `size()` (return `len(self._items)` under the lock), and drop the timeout and `close()` parts, which LeetCode doesn't ask for.

The one mistake to avoid: waiting with `if` instead of `while` (or `wait_for`). After a wake-up, another thread may already have taken the item, so the condition must be checked again.


## Problem: LC 1195 — Fizz Buzz Multithreaded

**How often asked:** occasional · **Builds on:** [Synchronization primitives](#synchronization-primitives)

Four threads: `fizz`, `buzz`, `fizzbuzz`, `number`. Together they print the FizzBuzz sequence 1..n.

**Idea:** a shared counter `i` + one `Condition`. Each thread waits until `i` is "its" kind of number (or done), prints, increments, and `notify_all()` (waiters have different predicates).

```python
from threading import Condition, Thread

class FizzBuzz:
    def __init__(self, n: int):
        self.n, self._i = n, 1
        self._cv = Condition()

    def _run(self, mine, act):
        with self._cv:
            while True:
                self._cv.wait_for(lambda: self._i > self.n or mine(self._i))
                if self._i > self.n:
                    return
                act(self._i)
                self._i += 1
                self._cv.notify_all()

    def fizz(self, printFizz):
        self._run(lambda i: i % 3 == 0 and i % 5 != 0, lambda i: printFizz())

    def buzz(self, printBuzz):
        self._run(lambda i: i % 5 == 0 and i % 3 != 0, lambda i: printBuzz())

    def fizzbuzz(self, printFizzBuzz):
        self._run(lambda i: i % 15 == 0, lambda i: printFizzBuzz())

    def number(self, printNumber):
        self._run(lambda i: i % 3 != 0 and i % 5 != 0, printNumber)

out = []
fb = FizzBuzz(15)
ts = [Thread(target=fb.fizz, args=(lambda: out.append("fizz"),)),
      Thread(target=fb.buzz, args=(lambda: out.append("buzz"),)),
      Thread(target=fb.fizzbuzz, args=(lambda: out.append("fizzbuzz"),)),
      Thread(target=fb.number, args=(lambda x: out.append(str(x)),))]
for t in ts: t.start()
for t in ts: t.join(2)
expected = ["fizzbuzz" if i % 15 == 0 else "fizz" if i % 3 == 0 else "buzz" if i % 5 == 0 else str(i)
            for i in range(1, 16)]
assert out == expected
```


## Problem: LC 1226 — The Dining Philosophers

**How often asked:** occasional · **Builds on:** [Deadlock, livelock, starvation](#deadlock-livelock-starvation)

5 philosophers, 5 forks; each needs both neighboring forks to eat. Naive "pick left, then right" deadlocks when all pick left at once.

**Fixes (know all three):**
1. **Lock ordering:** always pick the lower-numbered fork first → no cycle. *(used below)*
2. **Limit diners:** `Semaphore(4)` — at most 4 try at once, so one always gets both forks.
3. **Asymmetry:** odd philosophers pick left first, even pick right first.

```python
from threading import Lock, Thread

class DiningPhilosophers:
    def __init__(self):
        self._forks = [Lock() for _ in range(5)]

    def wantsToEat(self, philosopher, pickLeftFork, pickRightFork, eat, putLeftFork, putRightFork):
        left, right = philosopher, (philosopher + 1) % 5
        first, second = sorted((left, right))          # global order breaks the cycle
        with self._forks[first], self._forks[second]:
            pickLeftFork(); pickRightFork()
            eat()
            putLeftFork(); putRightFork()

dp = DiningPhilosophers()
meals = [0] * 5
def dine(p):
    for _ in range(50):
        dp.wantsToEat(p, *[lambda: None] * 2, lambda p=p: meals.__setitem__(p, meals[p] + 1),
                      *[lambda: None] * 2)
ts = [Thread(target=dine, args=(p,)) for p in range(5)]
for t in ts: t.start()
for t in ts: t.join(5)
assert not any(t.is_alive() for t in ts) and meals == [50] * 5
```

Edsger Dijkstra posed this problem in 1965 (as an exam exercise about computers competing for tape drives); Tony Hoare later gave it the philosophers-and-forks framing. It survives because it shows, in five lines of setup, how circular waiting turns into deadlock — and why "everyone grabs left first" is the bug.


## Problem: LC 1242 — Web Crawler Multithreaded

**How often asked:** common · **Builds on:** [Thread pools and futures](#thread-pools-and-futures), [Race conditions and critical sections](#race-conditions-and-critical-sections)

Crawl all URLs reachable from `startUrl` with the **same hostname**, using `htmlParser.getUrls(url)` (slow, blocking). Do it concurrently.

**Idea:** a thread pool runs the slow `getUrls` calls; the **main thread alone** owns the `seen` set (no lock needed) and submits new URLs as results arrive (`wait(FIRST_COMPLETED)`).

```python
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from urllib.parse import urlsplit

class Solution:
    def crawl(self, startUrl: str, htmlParser) -> list[str]:
        host = urlsplit(startUrl).hostname
        seen = {startUrl}
        with ThreadPoolExecutor(max_workers=8) as pool:
            pending = {pool.submit(htmlParser.getUrls, startUrl)}
            while pending:
                done, pending = wait(pending, return_when=FIRST_COMPLETED)
                for fut in done:
                    for url in fut.result():
                        if url not in seen and urlsplit(url).hostname == host:
                            seen.add(url)
                            pending.add(pool.submit(htmlParser.getUrls, url))
        return list(seen)

class FakeParser:
    graph = {
        "http://news.yahoo.com/news/topics/": ["http://news.yahoo.com/news", "http://news.google.com"],
        "http://news.yahoo.com/news": ["http://news.yahoo.com/us", "http://news.yahoo.com/news/topics/"],
        "http://news.yahoo.com/us": [],
        "http://news.google.com": ["http://news.yahoo.com/secret"],
    }
    def getUrls(self, url):
        time.sleep(0.01)
        return self.graph.get(url, [])

result = Solution().crawl("http://news.yahoo.com/news/topics/", FakeParser())
assert sorted(result) == ["http://news.yahoo.com/news", "http://news.yahoo.com/news/topics/",
                          "http://news.yahoo.com/us"]
```

**Follow-ups:** politeness per host (semaphore per host) · distributed crawl ([Web crawler](hld-problems.md#problem-web-crawler)) · why not let workers update `seen`? You can, with a lock, but single-owner state is simpler and race-free.


## Problem: Print 1 to N with K threads in turn

**How often asked:** common (a favourite warm-up; also asked as "odd/even with two threads") · **Builds on:** [Synchronization primitives](#synchronization-primitives)

K threads must print 1, 2, 3 … N between them, strictly in turn: thread 0 prints 1, thread 1 prints 2, …, thread K−1 prints K, thread 0 prints K+1, and so on.

**Idea:** one shared counter, one condition variable. Each thread waits until "the next number is mine" (`(next − 1) % K == my_id`) or everything is done, prints, increments, and wakes the others.

```python
from threading import Condition, Thread

def print_in_turn(n: int, k: int) -> list[tuple[int, int]]:
    out, cond, state = [], Condition(), {"next": 1}

    def worker(me: int) -> None:
        while True:
            with cond:
                cond.wait_for(lambda: state["next"] > n or (state["next"] - 1) % k == me)
                if state["next"] > n:
                    return
                out.append((me, state["next"]))
                state["next"] += 1
                cond.notify_all()

    threads = [Thread(target=worker, args=(i,)) for i in range(k)]
    for t in threads: t.start()
    for t in threads: t.join(5)
    return out

result = print_in_turn(10, 3)
assert [num for _, num in result] == list(range(1, 11))
assert all(me == (num - 1) % 3 for me, num in result)
# threads with nothing to print still exit
assert print_in_turn(1, 4) == [(0, 1)]
```

- **Why `notify_all`?** With one shared condition, `notify()` might wake the wrong thread, which goes back to sleep — and the right one never wakes (a lost wake-up). `notify_all` wakes everyone; only the right one proceeds.
- **Doing better for large K:** give each thread its own semaphore. Thread *i* waits on `sem[i]`, prints, then releases `sem[(i + 1) % K]`. Exactly one thread wakes each time — no thundering herd.
- **The exit condition matters:** every thread must be able to see "done", or `join()` hangs. That's the most common bug in this problem.

#### Variant: a traffic-light controller

"Two roads cross; never show green on both" is the same skill — making an invariant impossible to break — but usually solved with a state machine, not threads. One controller owns the cycle; lights are derived from the current phase, so both-green can't be represented.

```python
PHASES = [("NS", "GREEN", 30), ("NS", "YELLOW", 5), ("EW", "GREEN", 30), ("EW", "YELLOW", 5)]

def lights_at(t: int) -> dict[str, str]:
    t %= sum(d for _, _, d in PHASES)
    for road, colour, duration in PHASES:
        if t < duration:
            return {r: (colour if r == road else "RED") for r in ("NS", "EW")}
        t -= duration

assert lights_at(0) == {"NS": "GREEN", "EW": "RED"}
assert lights_at(32) == {"NS": "YELLOW", "EW": "RED"}
assert lights_at(40) == {"NS": "RED", "EW": "GREEN"}
assert all(list(lights_at(t).values()).count("GREEN") <= 1 for t in range(200))
```

A real controller adds a short all-red phase between roads, sensors that extend green when cars are waiting, and a pedestrian button — each a change to the phase list or how long a phase lasts, not to the invariant.


## Problem: Thread-safe singleton

**How often asked:** common · **Builds on:** [Creational](lld-oop.md#creational), [Memory model, atomic operations, CAS, lock-free](#memory-model-atomic-operations-cas-lock-free)

**Problem:** two threads call `get_instance()` at the same time on first use → two instances.

**Options**
- **Module-level instance** (Python's simplest; imports run once per process under the import lock).
- **Eager init** at class definition.
- **Double-checked locking:** check without the lock (fast path), lock, check again, create.
  - In Java the field must be `volatile` or another thread can see a half-constructed object.

```python
from threading import Barrier, Lock, Thread

class ConfigRegistry:
    _instance = None
    _lock = Lock()
    created = 0

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls.created += 1
                    cls._instance = super().__new__(cls)
        return cls._instance

start = Barrier(20)
seen = []
def worker():
    # release all threads at once to provoke the race
    start.wait()
    seen.append(ConfigRegistry())
ts = [Thread(target=worker) for _ in range(20)]
for t in ts: t.start()
for t in ts: t.join(2)
assert ConfigRegistry.created == 1 and all(s is seen[0] for s in seen)
```

**Follow-up:** "Why are singletons discouraged?" Hidden global state, hard to test. Prefer creating one instance at startup and injecting it.

#### Why double-checked locking was famously broken in Java

Before Java 5, double-checked locking was a well-known bug: the compiler or CPU could reorder the writes inside `new Config()`, so another thread could see a **non-null reference to a not-yet-constructed object** and use it. The fix came with the revised Java Memory Model (JSR-133, Java 5, 2004): declaring the field `volatile` forbids that reordering. That's why the Java version of this pattern always looks like `private static volatile Config instance;`. In Java, an even simpler safe option is the "holder class" idiom (the JVM initializes a nested class lazily and thread-safely), or an `enum` singleton.


## Problem: Bounded blocking queue / producer-consumer

**How often asked:** common · **Builds on:** [Synchronization primitives](#synchronization-primitives), [Backpressure](distributed-systems.md#backpressure)

**Problem:** producers generate work faster or slower than consumers process it. Need a buffer that blocks producers when full (**backpressure**) and blocks consumers when empty, plus clean **shutdown**.

**Design**
- `deque` + one `Lock` + two `Condition`s.
- `put(item, timeout)` / `get(timeout)` raise `TimeoutError` instead of hanging forever.
- `close()`: wakes everyone; `put` after close fails; `get` drains remaining items, then raises `Closed` → consumers exit their loop.

```python
from collections import deque
from threading import Condition, Lock, Thread

class Closed(Exception): ...

class BlockingQueue:
    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._items, self._cap, self._closed = deque(), capacity, False
        self._lock = Lock()
        self._not_full = Condition(self._lock)
        self._not_empty = Condition(self._lock)

    def put(self, item, timeout: float | None = None) -> None:
        with self._not_full:
            if not self._not_full.wait_for(lambda: self._closed or len(self._items) < self._cap, timeout):
                raise TimeoutError("queue full")
            if self._closed:
                raise Closed()
            self._items.append(item)
            self._not_empty.notify()

    def get(self, timeout: float | None = None):
        with self._not_empty:
            if not self._not_empty.wait_for(lambda: self._items or self._closed, timeout):
                raise TimeoutError("queue empty")
            if not self._items:              # closed and fully drained
                raise Closed()
            item = self._items.popleft()
            self._not_full.notify()
            return item

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self._not_full.notify_all()
            self._not_empty.notify_all()

q = BlockingQueue(5)
consumed, consumed_lock = [], Lock()

def producer(pid):
    for i in range(100):
        q.put(pid * 1000 + i)

def consumer():
    while True:
        try:
            item = q.get()
        except Closed:
            return
        with consumed_lock:
            consumed.append(item)

producers = [Thread(target=producer, args=(p,)) for p in range(3)]
consumers = [Thread(target=consumer) for _ in range(2)]
for t in producers + consumers: t.start()
for t in producers: t.join(5)
# all produced -> let consumers drain and exit
q.close()
for t in consumers: t.join(5)
assert sorted(consumed) == sorted(p * 1000 + i for p in range(3) for i in range(100))
try:
    BlockingQueue(1).get(timeout=0.01); assert False
except TimeoutError:
    pass
```

**Follow-ups**
- *Why `wait_for` (loop) and not a single `wait`?* Spurious wakeups; another consumer may take the item first.
- *Why two conditions?* Producers wait for "not full", consumers for "not empty"; a single condition would need `notify_all` and wake the wrong side.
- *Full-queue policy alternatives:* block (backpressure), drop newest/oldest, or reject with an error (load shedding).

This is essentially Java's `ArrayBlockingQueue`: one lock and two conditions, `notEmpty` and `notFull`, exactly as here. Python's `queue.Queue` is built the same way (a mutex plus `not_empty`/`not_full`/`all_tasks_done` conditions). Writing it yourself in an interview shows you understand what those library classes do under the hood.


## Problem: Thread-safe LRU cache

**How often asked:** common · **Builds on:** [Problem: LRU cache and LFU cache (with TTL)](lld-problems.md#problem-lru-cache-and-lfu-cache-with-ttl), [Pessimistic vs optimistic concurrency](#pessimistic-vs-optimistic-concurrency)

**Problem:** LRU `get` *moves the key to the front*, so even reads mutate shared structure. Concurrent access corrupts the linked list/`OrderedDict`.

**Options**
1. **One lock around every operation.** Simple, correct. Bottleneck under heavy contention.
2. **Read-write lock?** Doesn't help: `get` is a write (recency update).
3. **Segmented (striped) cache:** N independent LRU segments, each with its own lock; `segment = hash(key) % N`. Concurrency ≈ N. Tradeoff: eviction is per segment (approximate global LRU).
4. Production caches (Caffeine in Java) buffer recency updates and apply them in batches.

```python
from collections import OrderedDict
from threading import Lock, Thread

class LockedLRU:
    def __init__(self, capacity: int):
        self._cap, self._data, self._lock = capacity, OrderedDict(), Lock()

    def get(self, key):
        with self._lock:
            if key not in self._data:
                return None
            self._data.move_to_end(key)
            return self._data[key]

    def put(self, key, value) -> None:
        with self._lock:
            self._data[key] = value
            self._data.move_to_end(key)
            if len(self._data) > self._cap:
                self._data.popitem(last=False)

    def __len__(self):
        with self._lock:
            return len(self._data)

class SegmentedLRU:
    def __init__(self, capacity: int, segments: int = 16):
        per = max(1, capacity // segments)
        self._segments = [LockedLRU(per) for _ in range(segments)]

    def _seg(self, key):
        return self._segments[hash(key) % len(self._segments)]

    def get(self, key):
        return self._seg(key).get(key)

    def put(self, key, value) -> None:
        self._seg(key).put(key, value)

    def __len__(self):
        return sum(len(s) for s in self._segments)

for cache in (LockedLRU(100), SegmentedLRU(128, segments=8)):
    def hammer(tid, cache=cache):
        for i in range(2000):
            key = (tid * 7 + i) % 300
            if cache.get(key) is None:
                cache.put(key, key * 2)
            else:
                assert cache.get(key) in (None, key * 2)   # may be evicted in between
    ts = [Thread(target=hammer, args=(t,)) for t in range(8)]
    for t in ts: t.start()
    for t in ts: t.join(10)
    assert len(cache) <= 128

lru = LockedLRU(2)
lru.put("a", 1); lru.put("b", 2); lru.get("a"); lru.put("c", 3)
assert lru.get("b") is None and lru.get("a") == 1
```

**Follow-up: cache stampede in-process** — many threads miss the same key and all call the slow loader. Fix with **per-key single-flight**: the first thread loads; others wait on that key's `Event`/`Future` and reuse its result.


## Problem: Thread-safe rate limiter

**How often asked:** common · **Builds on:** [Problem: Rate limiter](lld-problems.md#problem-rate-limiter), [Race conditions and critical sections](#race-conditions-and-critical-sections)

[Problem: Rate limiter](lld-problems.md#problem-rate-limiter) already wraps every `allow()` in **one lock**. That's correct — the token bucket's read-modify-write of `tokens` can't interleave — but it makes every client wait for every other client. The interview follow-up is "make it scale across many threads". The change is small:

```diff
 class RateLimiter:
     def __init__(self, strategy_factory, clock=monotonic):
-        self._lock = Lock()                       # one lock for every client
+        self._create_lock = Lock()                # only guards creating a client's limiter

     def allow(self, client_id):
-        with self._lock:
-            limiter = self._limiters.get(client_id) or create(...)
-            return limiter.allow(self._clock())
+        limiter = self._limiters.get(client_id)
+        if limiter is None:
+            with self._create_lock:
+                limiter = self._limiters.get(client_id) or create(Locked(...))
+        return limiter.allow(self._clock())        # Locked(): each client has its own lock
```

- Each client's strategy is wrapped in a small **decorator** that owns a lock, so two clients never wait for each other and no strategy class changes.
- Creating a limiter is check-then-act, so it happens under its own lock with a second check inside (two threads seeing "missing" must not create two buckets). In Java this is `ConcurrentHashMap.computeIfAbsent`.

```python
from threading import Barrier, Lock, Thread
from time import monotonic

class TokenBucket:                                 # same as in the rate limiter chapter
    def __init__(self, capacity: int, refill_per_sec: float):
        self._cap, self._rate = capacity, refill_per_sec
        self._tokens, self._last = float(capacity), None

    def allow(self, now):
        if self._last is not None:
            self._tokens = min(self._cap, self._tokens + (now - self._last) * self._rate)
        self._last = now
        if self._tokens >= 1:
            self._tokens -= 1
            return True
        return False

class Locked:
    """Wraps any rate-limit strategy with its own lock."""
    def __init__(self, inner):
        self._inner, self._lock = inner, Lock()

    def allow(self, now):
        with self._lock:
            return self._inner.allow(now)

class ConcurrentRateLimiter:
    def __init__(self, strategy_factory, clock=monotonic):
        self._factory, self._clock = strategy_factory, clock
        self._limiters: dict[str, Locked] = {}
        self._create_lock = Lock()

    def allow(self, client_id: str) -> bool:
        limiter = self._limiters.get(client_id)
        if limiter is None:
            with self._create_lock:
                limiter = self._limiters.get(client_id)
                if limiter is None:
                    limiter = self._limiters[client_id] = Locked(self._factory(client_id))
        return limiter.allow(self._clock())

frozen = [0.0]
# no refill
rl = ConcurrentRateLimiter(lambda cid: TokenBucket(50, 1), clock=lambda: frozen[0])
start = Barrier(10)
allowed, count_lock = [0], Lock()

def burst():
    start.wait()
    ok = sum(rl.allow("same-client") for _ in range(20))
    with count_lock:
        allowed[0] += ok

ts = [Thread(target=burst) for _ in range(10)]
for t in ts: t.start()
for t in ts: t.join(5)
assert allowed[0] == 50                       # 200 attempts, exactly capacity admitted
assert len(rl._limiters) == 1                 # the 10 racing threads created one bucket
```

**Follow-ups:** many servers → Redis + Lua ([Problem: Rate limiter (distributed)](hld-problems.md#problem-rate-limiter-distributed)) · idle buckets → evict by last access · millions of clients → lock striping (N locks, `hash(client) % N`) instead of one lock object per client.


## Problem: Thread pool from scratch

**How often asked:** common · **Builds on:** [Thread pools and futures](#thread-pools-and-futures), [Problem: Bounded blocking queue / producer-consumer](#problem-bounded-blocking-queue--producer-consumer)

**Problem:** implement `submit(fn, *args) → Future` and `shutdown(wait=True)` with N worker threads.

**Design**
- Task queue (`queue.Queue`), N workers looping on `get()`.
- Each task carries a `concurrent.futures.Future`; the worker sets the result or exception.
- Shutdown: stop accepting tasks, push one **sentinel** (`None`) per worker *after* queued tasks so they drain first, then join.

```python
import queue
from concurrent.futures import Future
from threading import Lock, Thread, current_thread

class ThreadPool:
    def __init__(self, workers: int):
        self._tasks: queue.Queue = queue.Queue()
        self._lock = Lock()
        self._shutdown = False
        self._workers = [Thread(target=self._work, name=f"worker-{i}") for i in range(workers)]
        for w in self._workers:
            w.start()

    def submit(self, fn, *args, **kwargs) -> Future:
        # no submit can slip in after shutdown's sentinels
        with self._lock:
            if self._shutdown:
                raise RuntimeError("pool is shut down")
            fut = Future()
            self._tasks.put((fut, fn, args, kwargs))
            return fut

    def _work(self):
        while True:
            task = self._tasks.get()
            if task is None:
                return
            fut, fn, args, kwargs = task
            if not fut.set_running_or_notify_cancel():   # cancelled before it started
                continue
            try:
                fut.set_result(fn(*args, **kwargs))
            except BaseException as exc:
                fut.set_exception(exc)

    def shutdown(self, wait: bool = True) -> None:
        with self._lock:
            if self._shutdown:
                return
            self._shutdown = True
            for _ in self._workers:
                self._tasks.put(None)
        if wait:
            for w in self._workers:
                w.join()

pool = ThreadPool(4)
futures = [pool.submit(lambda x: (x * x, current_thread().name), i) for i in range(20)]
bad = pool.submit(lambda: 1 / 0)
assert [f.result(timeout=2)[0] for f in futures] == [i * i for i in range(20)]
assert len({f.result()[1] for f in futures}) <= 4
assert isinstance(bad.exception(timeout=2), ZeroDivisionError)
pool.shutdown()
try:
    pool.submit(print); assert False
except RuntimeError:
    pass
```

**Follow-ups:** bounded task queue + rejection policy (block caller / reject / run in caller thread) · dynamic sizing (core vs max threads) · per-task timeouts (`future.result(timeout)` on the caller side; truly killing a running Python thread isn't possible — design tasks to check a cancel flag).

#### The `ThreadPoolExecutor` gotcha interviewers love

Java's `ThreadPoolExecutor` takes a core size, a max size and a queue. Most people assume it grows from core to max as load rises. It doesn't: it creates threads up to **core**, then puts new tasks in the **queue**, and only creates threads beyond core when the queue is **full**. With an unbounded queue (the default in `Executors.newFixedThreadPool`) the pool never grows past core and the queue can grow until memory runs out. That's why the follow-up in this chapter about bounding the queue and choosing a rejection policy matters so much in practice.


## Problem: Delayed task scheduler

**How often asked:** common · **Builds on:** [Problem: Task scheduler / job scheduler](lld-problems.md#problem-task-scheduler--job-scheduler), [Synchronization primitives](#synchronization-primitives)

**Problem:** `schedule(fn, delay)`, `schedule_every(fn, interval)`, `cancel(id)`; run each task at its time. Like `ScheduledExecutorService` / a cron runner.

**Design**
- Min-heap of `(run_at, task_id, fn, interval)`; a scheduler thread waits on a `Condition` **with a timeout = time until the earliest task**.
- New task earlier than the current head → `notify()` so the thread re-computes its wait.
- `cancel` is lazy: mark the ID; skip it when popped.
- Run tasks **outside the lock** (and ideally on a worker pool, so a slow task doesn't delay others).

```python
import heapq
import time
from itertools import count
from threading import Condition, Thread

class TaskScheduler:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._heap: list = []
        self._cv = Condition()
        self._ids = count(1)
        self._cancelled: set[int] = set()
        self._running = True
        # daemon: a forgotten shutdown() must not keep the process alive; pending
        # timers are dropped on exit, which is acceptable for this scheduler
        self._thread = Thread(target=self._loop, daemon=True)
        self._thread.start()

    def schedule(self, fn, delay: float, interval: float | None = None) -> int:
        with self._cv:
            task_id = next(self._ids)
            heapq.heappush(self._heap, (self._clock() + delay, task_id, fn, interval))
            self._cv.notify()                     # head may have changed
            return task_id

    def schedule_every(self, fn, interval: float) -> int:
        return self.schedule(fn, 0, interval)

    def cancel(self, task_id: int) -> None:
        with self._cv:
            self._cancelled.add(task_id)

    def _next_due(self):
        """Wait until a task is due; return it, or None on shutdown. Lock is held."""
        while self._running:
            if not self._heap:
                self._cv.wait()
                continue
            run_at, task_id, fn, interval = self._heap[0]
            wait = run_at - self._clock()
            if wait > 0:
                self._cv.wait(wait)
                continue
            heapq.heappop(self._heap)
            if task_id in self._cancelled:
                self._cancelled.discard(task_id)
                continue
            if interval:
                heapq.heappush(self._heap, (run_at + interval, task_id, fn, interval))
            return fn
        return None

    def _loop(self):
        while True:
            with self._cv:
                fn = self._next_due()
            if fn is None:
                return
            try:
                fn()                              # outside the lock
            # one bad task must not kill the scheduler
            except Exception as exc:
                print("task failed:", exc)

    def shutdown(self):
        with self._cv:
            self._running = False
            self._cv.notify_all()
        self._thread.join(2)

events = []
s = TaskScheduler()
s.schedule(lambda: events.append("b"), 0.10)
s.schedule(lambda: events.append("a"), 0.05)
c = s.schedule(lambda: events.append("c"), 0.15)
s.cancel(c)
tick = s.schedule_every(lambda: events.append("tick"), 0.04)
time.sleep(0.3)
s.cancel(tick)
s.shutdown()
assert events.index("a") < events.index("b") and "c" not in events
assert events.count("tick") >= 4
```

**Follow-ups:** persistence/restarts → store tasks in a DB, poll due ones ([Distributed job scheduler (cron at scale)](hld-problems.md#problem-distributed-job-scheduler-cron-at-scale)) · fixed-rate vs fixed-delay (next run from scheduled time vs from completion) · many schedulers → claim tasks atomically (`SELECT ... FOR UPDATE SKIP LOCKED`).


## Problem: Connection pool

**How often asked:** occasional · **Builds on:** [Synchronization primitives](#synchronization-primitives), [Connection pooling](databases.md#connection-pooling)

**Problem:** creating DB connections is slow, and the DB allows a limited number. Reuse up to `max_size` connections; callers wait (with timeout) when all are busy; broken connections get replaced.

**Design**
- `Semaphore(max_size)` limits how many are **checked out** at once.
- `idle` deque (under a lock) holds connections ready for reuse; create lazily when idle is empty.
- Validate on borrow (`is_alive`), discard broken ones.
- Context manager guarantees return even if the caller raises (no leaks).

```python
import time
from collections import deque
from contextlib import contextmanager
from threading import Lock, Semaphore, Thread

class PoolTimeout(Exception): ...

class ConnectionPool:
    def __init__(self, factory, max_size: int, is_alive=lambda c: True):
        self._factory, self._is_alive = factory, is_alive
        self._permits = Semaphore(max_size)
        self._idle: deque = deque()
        self._lock = Lock()

    def acquire(self, timeout: float | None = None):
        if not self._permits.acquire(timeout=timeout):
            raise PoolTimeout("no connection available")
        try:
            while True:
                with self._lock:
                    conn = self._idle.popleft() if self._idle else None
                if conn is None:
                    return self._factory()           # create outside the lock (slow)
                if self._is_alive(conn):
                    return conn
                # broken idle connection: drop it and try the next one
        except BaseException:
            # factory failed: give the permit back
            self._permits.release()
            raise

    def release(self, conn, broken: bool = False) -> None:
        if not broken:
            with self._lock:
                self._idle.append(conn)
        self._permits.release()

    @contextmanager
    def connection(self, timeout: float | None = None):
        conn = self.acquire(timeout)
        try:
            yield conn
        except Exception:
            # conservative: don't reuse after an error
            self.release(conn, broken=True)
            raise
        else:
            self.release(conn)

created, stats_lock = [0], Lock()
in_use, peak = [0], [0]

def factory():
    with stats_lock:
        created[0] += 1
        return {"id": created[0]}

pool = ConnectionPool(factory, max_size=2)

def query():
    with pool.connection(timeout=2) as conn:
        with stats_lock:
            in_use[0] += 1
            peak[0] = max(peak[0], in_use[0])
        time.sleep(0.02)
        with stats_lock:
            in_use[0] -= 1

ts = [Thread(target=query) for _ in range(8)]
for t in ts: t.start()
for t in ts: t.join(5)
assert peak[0] <= 2 and created[0] <= 2

with pool.connection() as c1, pool.connection() as c2:
    try:
        pool.acquire(timeout=0.01); assert False
    except PoolTimeout:
        pass
```

**Follow-ups:** idle timeout/max lifetime (close old connections) · min idle (pre-warm) · pool size math: `workers × pool_size ≤ DB max_connections` — every app process has its own pool (see [How servers handle concurrent requests](networking.md#how-servers-handle-concurrent-requests)) · async pools (`asyncpg.create_pool`).

#### How big should the pool be?

The intuition "more connections = more throughput" is wrong past a small number. A database has a fixed number of CPU cores and disks; more concurrent queries than it can execute just queue inside the database and add context-switching and lock contention. The HikariCP project's well-known "About Pool Sizing" article makes this point and cites a long-standing PostgreSQL rule of thumb: connections ≈ (CPU cores × 2) + effective disk spindles — a starting point to measure from, not a law. In practice, a pool of a few dozen connections often outperforms hundreds, and many app instances each with a large pool is a common way to overload a database ([Connection pooling](databases.md#connection-pooling)).


## Problem: In-memory pub-sub with concurrent subscribers

**How often asked:** common · **Builds on:** [Problem: Notification / pub-sub system](lld-problems.md#problem-notification--pub-sub-system), [Problem: Bounded blocking queue / producer-consumer](#problem-bounded-blocking-queue--producer-consumer)

**Problem:** publishers push messages to a topic; each subscriber processes them on its own. A slow subscriber must **not** block the publisher or other subscribers.

**Design**
- Each subscriber gets its **own bounded queue + its own worker thread** (isolation).
- `publish` does a non-blocking `put_nowait` to each queue; on full → apply a policy (here: drop and count; alternatives: block, drop oldest).
- Callback exceptions are caught so one bad message doesn't kill the subscriber thread.
- `close()` sends a sentinel to each subscriber and joins.

```python
import queue
import time
from threading import Event, Lock, Thread

_STOP = object()

class Subscriber:
    def __init__(self, name, handler, capacity):
        self.name, self._handler = name, handler
        self.queue: queue.Queue = queue.Queue(capacity)
        self.dropped, self.drop_lock = 0, Lock()        # publishers may run concurrently
        self.thread = Thread(target=self._run)        # stopped by PubSub.close()
        self.thread.start()

    def _run(self):
        while True:
            msg = self.queue.get()
            if msg is _STOP:
                return
            try:
                self._handler(msg)
            except Exception as exc:
                print(f"{self.name} failed on {msg!r}: {exc}")

class PubSub:
    def __init__(self):
        self._topics: dict[str, list[Subscriber]] = {}
        self._lock = Lock()

    def subscribe(self, topic, name, handler, capacity=100) -> Subscriber:
        sub = Subscriber(name, handler, capacity)
        with self._lock:
            self._topics.setdefault(topic, []).append(sub)
        return sub

    def publish(self, topic, msg) -> None:
        with self._lock:
            # snapshot; don't hold the lock while delivering
            subs = list(self._topics.get(topic, ()))
        for sub in subs:
            try:
                sub.queue.put_nowait(msg)
            except queue.Full:
                with sub.drop_lock:                    # policy: drop for slow consumers
                    sub.dropped += 1

    def close(self) -> None:
        with self._lock:
            subs = [s for group in self._topics.values() for s in group]
        for s in subs:
            s.queue.put(_STOP)
        for s in subs:
            s.thread.join(2)

fast_seen, slow_seen = [], []
bus = PubSub()
bus.subscribe("orders", "fast", fast_seen.append)
slow = bus.subscribe("orders", "slow", lambda m: (time.sleep(0.01), slow_seen.append(m)), capacity=5)
started = time.monotonic()
for i in range(50):
    bus.publish("orders", i)
# publisher never waited on the slow subscriber
assert time.monotonic() - started < 0.2
bus.close()
assert fast_seen == list(range(50))
assert slow.dropped > 0 and len(slow_seen) + slow.dropped == 50

# several publishers at once: every drop is still counted
gate, stuck_seen = Event(), []
bus2 = PubSub()
stuck = bus2.subscribe("t", "stuck", lambda m: (gate.wait(2), stuck_seen.append(m)), capacity=1)
pubs = [Thread(target=lambda: [bus2.publish("t", i) for i in range(2000)]) for _ in range(4)]
for t in pubs: t.start()
for t in pubs: t.join(5)
gate.set(); bus2.close()
assert len(stuck_seen) + stuck.dropped == 8000
```

**Follow-ups:** guaranteed delivery → don't drop; persist to a log and let subscribers track offsets (see [Problem: Notification / pub-sub system](lld-problems.md#problem-notification--pub-sub-system)) · ordering per key with parallelism → several worker threads, route by `hash(key) % workers` · retries with backoff → re-enqueue with attempt count, DLQ after N.


## Problem: Hit counter (concurrent)

**How often asked:** common · **Builds on:** [Race conditions and critical sections](#race-conditions-and-critical-sections)

**Problem:** `hit(timestamp)` and `get_hits(timestamp)` = hits in the last 300 seconds; many threads call `hit` concurrently. (LeetCode 362 + concurrency follow-up.)

**Design**
- 300 circular buckets: `times[i]`, `counts[i]` where `i = ts % 300`. If `times[i] != ts`, the bucket is stale → reset it.
- O(1) `hit`, O(300) `get_hits`, constant memory regardless of traffic.
- A lock protects the bucket update (read-modify-write). For extreme rates, stripe counters per thread and sum on read.

```python
from threading import Lock, Thread

class HitCounter:
    WINDOW = 300

    def __init__(self):
        self._times = [0] * self.WINDOW
        self._counts = [0] * self.WINDOW
        self._lock = Lock()

    def hit(self, timestamp: int) -> None:
        i = timestamp % self.WINDOW
        with self._lock:
            if self._times[i] != timestamp:
                self._times[i], self._counts[i] = timestamp, 0
            self._counts[i] += 1

    def get_hits(self, timestamp: int) -> int:
        with self._lock:
            return sum(c for t, c in zip(self._times, self._counts)
                       if timestamp - t < self.WINDOW)

hc = HitCounter()
ts = [Thread(target=lambda: [hc.hit(1) for _ in range(1000)]) for _ in range(8)]
for t in ts: t.start()
for t in ts: t.join(5)
assert hc.get_hits(1) == 8000
hc.hit(300)
assert hc.get_hits(300) == 8001
assert hc.get_hits(301) == 1          # hits at t=1 fell out of the window
```

**Follow-ups:** out-of-order timestamps (only reset if the new timestamp is newer) · per-second granularity too coarse → finer buckets · distributed → Redis `INCR` on `hits:{ts}` keys with TTL and sum, or a sliding-window counter.


## Problem: Bank transfer without deadlock

**How often asked:** common · **Builds on:** [Deadlock, livelock, starvation](#deadlock-livelock-starvation)

**Problem:** `transfer(a, b, amt)` locks `a` then `b`. Concurrently `transfer(b, a, …)` locks `b` then `a` → **deadlock**.

**Fix:** always lock the two accounts in a **global order** (by account ID). Also validate inside the locks (balance can change between check and debit otherwise). Transfers to self → reject (or would double-lock a non-reentrant lock).

```python
import random
from threading import Lock, Thread

class InsufficientFunds(Exception): ...

class Account:
    def __init__(self, account_id: int, balance: int):
        self.id, self.balance = account_id, balance
        self.lock = Lock()

def transfer(src: Account, dst: Account, amount: int) -> None:
    if src is dst or amount <= 0:
        raise ValueError("invalid transfer")
    first, second = (src, dst) if src.id < dst.id else (dst, src)
    with first.lock, second.lock:
        if src.balance < amount:
            raise InsufficientFunds(src.id)
        src.balance -= amount
        dst.balance += amount

accounts = [Account(i, 1000) for i in range(4)]

def random_transfers():
    rng = random.Random()
    for _ in range(2000):
        a, b = rng.sample(accounts, 2)
        try:
            transfer(a, b, rng.randint(1, 50))
        except InsufficientFunds:
            pass

ts = [Thread(target=random_transfers) for _ in range(8)]
for t in ts: t.start()
for t in ts: t.join(10)
assert not any(t.is_alive() for t in ts)                 # no deadlock
assert sum(a.balance for a in accounts) == 4000          # money conserved
assert all(a.balance >= 0 for a in accounts)
```

**Follow-ups**
- *Locks across services/DB?* Same rule: `SELECT ... FROM accounts WHERE id IN (a, b) ORDER BY id FOR UPDATE`.
- *Alternative without ordering:* `acquire(timeout=…)` on the second lock; on failure release the first, back off randomly, retry.
- *Audit trail?* Ledger entries for each transfer ([Payment system / digital wallet](hld-problems.md#problem-payment-system--digital-wallet)).


## Problem: Read-write lock from scratch

**How often asked:** occasional · **Builds on:** [Synchronization primitives](#synchronization-primitives)

**Problem:** many readers can safely read together; writers need exclusive access. Python has no built-in RW lock.

**Design (writer-preferring, to avoid writer starvation)**
- State: `readers` (active count), `writer` (bool), `waiting_writers`.
- Reader enters when there's no active writer **and no waiting writer**.
- Writer enters when no active writer and `readers == 0`.
- One `Condition`; `notify_all` on release (readers and writers wait on different predicates).

```python
import time
from contextlib import contextmanager
from threading import Condition, Lock, Thread

class ReadWriteLock:
    def __init__(self):
        self._cv = Condition()
        self._readers = 0
        self._writer = False
        self._waiting_writers = 0

    def acquire_read(self):
        with self._cv:
            self._cv.wait_for(lambda: not self._writer and self._waiting_writers == 0)
            self._readers += 1

    def release_read(self):
        with self._cv:
            self._readers -= 1
            if self._readers == 0:
                self._cv.notify_all()

    def acquire_write(self):
        with self._cv:
            self._waiting_writers += 1
            try:
                self._cv.wait_for(lambda: not self._writer and self._readers == 0)
            finally:
                self._waiting_writers -= 1
            self._writer = True

    def release_write(self):
        with self._cv:
            self._writer = False
            self._cv.notify_all()

    @contextmanager
    def read(self):
        self.acquire_read()
        try:
            yield
        finally:
            self.release_read()

    @contextmanager
    def write(self):
        self.acquire_write()
        try:
            yield
        finally:
            self.release_write()

rw = ReadWriteLock()
data = {"x": 0, "y": 0}                 # invariant: x == y whenever nobody is writing
state, state_lock = {"readers": 0, "writers": 0, "max_readers": 0, "bad": 0}, Lock()

def reader():
    for _ in range(200):
        with rw.read():
            with state_lock:
                state["readers"] += 1
                state["max_readers"] = max(state["max_readers"], state["readers"])
                if state["writers"]:
                    state["bad"] += 1
            if data["x"] != data["y"]:
                state["bad"] += 1
            time.sleep(0.0001)
            with state_lock:
                state["readers"] -= 1

def writer():
    for _ in range(50):
        with rw.write():
            with state_lock:
                state["writers"] += 1
                if state["writers"] > 1 or state["readers"]:
                    state["bad"] += 1
            data["x"] += 1
            time.sleep(0.0001)
            data["y"] += 1
            with state_lock:
                state["writers"] -= 1

ts = [Thread(target=reader) for _ in range(6)] + [Thread(target=writer) for _ in range(2)]
for t in ts: t.start()
for t in ts: t.join(20)
assert state["bad"] == 0 and data == {"x": 100, "y": 100}
assert state["max_readers"] > 1          # readers really did overlap
```

**Follow-ups:** reader-preferring vs writer-preferring vs fair (FIFO ticket) · upgrading read → write deadlocks if two readers both try (disallow it, or release-then-acquire and re-validate) · when *not* to use one: short critical sections — a plain mutex is often faster.

Java ships `ReentrantReadWriteLock` (with an optional fair mode) and, since Java 8, `StampedLock`, which adds **optimistic reads**: read without locking, then check a stamp to see whether a writer intervened, and retry only if one did. For read-heavy data with rare writes that's faster than taking even a read lock — the same optimistic-concurrency idea databases use with version columns.


## Problem: Movie ticket booking (BookMyShow)

**How often asked:** very common · **Builds on:** [Race conditions and critical sections](#race-conditions-and-critical-sections), [Validate → compute → commit](lld-oop.md#validate--compute--commit), [Problem: Ticket booking (BookMyShow / Ticketmaster)](hld-problems.md#problem-ticket-booking-bookmyshow--ticketmaster)

**Clarify:** cities → theaters → screens → shows; seat types with prices; select seats → **hold** (10 min) → pay → confirm; hold expiry; cancellation with refund; concurrent users on the same seats.

**Entities**
- `Seat(id, seat_type)` (screen layout) · `Show(id, movie, starts_at, seats)` — seat status is **per show**, not per screen.
- `SeatState(status, hold_id, expires_at, booking_id)` · `Hold(id, user, show, seats, amount, expires_at)` · `Booking(id, hold_id, user, show, seats, amount, status)`.
- `PricingStrategy` (by seat type; could add weekend/dynamic).
- `PaymentGateway` (interface; fake in tests).
- `BookingService` — owns seat states, holds, bookings; **lock per show**.

**Invariants**
- A seat in a show is held by at most one live hold or booked by at most one booking.
- A hold is all-or-nothing across its seats.
- Confirming the same hold twice returns the same booking (idempotent) and charges once.
- **The payment call happens outside the lock.** A gateway call can take seconds; holding the show's lock that long would stall every other user booking that show. So `confirm` marks the hold as *paying* under the lock (expiry can no longer free its seats), releases the lock, charges, then takes the lock again to commit — or, if the charge failed, to put the hold back. `cancel` likewise frees the seats under the lock and refunds after releasing it.

```python
from dataclasses import dataclass
from enum import Enum, auto
from itertools import count
import threading
from threading import Lock
from time import monotonic

class SeatStatus(Enum):
    AVAILABLE = auto()
    HELD = auto()
    BOOKED = auto()

class BookingError(Exception): ...
class SeatUnavailable(BookingError): ...
class HoldExpired(BookingError): ...
class PaymentFailed(BookingError): ...

@dataclass(frozen=True)
class Seat:
    id: str
    seat_type: str

@dataclass(frozen=True)
class Show:
    id: str
    movie: str
    starts_at: str
    seats: tuple[Seat, ...]

@dataclass
class SeatState:
    status: SeatStatus = SeatStatus.AVAILABLE
    hold_id: int | None = None
    expires_at: float = 0.0
    booking_id: int | None = None

@dataclass(frozen=True)
class Hold:
    id: int
    user: str
    show_id: str
    seat_ids: tuple[str, ...]
    amount: int
    expires_at: float

@dataclass
class Booking:
    id: int
    hold_id: int
    user: str
    show_id: str
    seat_ids: tuple[str, ...]
    amount: int
    status: str = "CONFIRMED"

class FakeGateway:
    def __init__(self): self.charged, self.refunded, self.fail = {}, [], False
    def charge(self, amount: int, idempotency_key: str) -> bool:
        if self.fail:
            return False
        self.charged.setdefault(idempotency_key, amount)      # idempotent on the key
        return True
    def refund(self, amount: int, key: str) -> None:
        self.refunded.append((key, amount))

class BookingService:
    HOLD_SECONDS = 600

    def __init__(self, prices: dict[str, int], gateway, clock=monotonic):
        self._prices, self._gateway, self._clock = prices, gateway, clock
        self._shows: dict[str, Show] = {}
        self._seats: dict[str, dict[str, SeatState]] = {}
        self._locks: dict[str, Lock] = {}
        self._holds: dict[int, Hold] = {}
        self._bookings: dict[int, Booking] = {}
        self._booking_by_hold: dict[int, int] = {}
        # holds whose payment is in flight
        self._paying: set[int] = set()
        self._ids = count(1)

    def add_show(self, show: Show) -> None:
        self._shows[show.id] = show
        self._seats[show.id] = {s.id: SeatState() for s in show.seats}
        self._locks[show.id] = Lock()

    def _free(self, st: SeatState, now: float) -> bool:
        if st.status is SeatStatus.AVAILABLE:
            return True
        return (st.status is SeatStatus.HELD and st.expires_at <= now
                # an in-flight payment keeps its seats
                and st.hold_id not in self._paying)

    def available(self, show_id: str) -> list[str]:
        with self._locks[show_id]:
            now = self._clock()
            return sorted(sid for sid, st in self._seats[show_id].items() if self._free(st, now))

    def hold(self, user: str, show_id: str, seat_ids: list[str]) -> Hold:
        if show_id not in self._shows:
            raise BookingError("unknown show")
        if not seat_ids or len(set(seat_ids)) != len(seat_ids):
            raise BookingError("seat list empty or has duplicates")
        seats = self._seats[show_id]
        if any(s not in seats for s in seat_ids):
            raise BookingError("unknown seat")
        types = {s.id: s.seat_type for s in self._shows[show_id].seats}
        with self._locks[show_id]:
            now = self._clock()
            taken = [s for s in seat_ids if not self._free(seats[s], now)]
            if taken:
                raise SeatUnavailable(taken)                  # nothing changed
            hold = Hold(next(self._ids), user, show_id, tuple(seat_ids),
                        sum(self._prices[types[s]] for s in seat_ids), now + self.HOLD_SECONDS)
            for s in seat_ids:
                seats[s] = SeatState(SeatStatus.HELD, hold.id, hold.expires_at)
            self._holds[hold.id] = hold
            return hold

    def confirm(self, hold_id: int) -> Booking:
        hold = self._holds.get(hold_id)
        if hold is None:
            raise BookingError("unknown hold")
        lock, seats = self._locks[hold.show_id], self._seats[hold.show_id]
        with lock:                                            # 1. validate and claim
            if hold_id in self._booking_by_hold:              # idempotent retry
                return self._bookings[self._booking_by_hold[hold_id]]
            if hold_id in self._paying:
                raise BookingError("payment already in progress")
            now = self._clock()
            if any(seats[s].hold_id != hold_id or seats[s].status is not SeatStatus.HELD
                   or seats[s].expires_at <= now for s in hold.seat_ids):
                raise HoldExpired(hold_id)
            self._paying.add(hold_id)
        # 2. slow network call with no lock held; the key makes a retried charge safe
        ok = self._gateway.charge(hold.amount, idempotency_key=f"hold-{hold_id}")
        with lock:                                            # 3. commit or undo
            self._paying.discard(hold_id)
            if not ok:
                # seats stay HELD; user may retry
                raise PaymentFailed(hold_id)
            booking = Booking(next(self._ids), hold_id, hold.user, hold.show_id, hold.seat_ids, hold.amount)
            for s in hold.seat_ids:
                seats[s] = SeatState(SeatStatus.BOOKED, booking_id=booking.id)
            self._bookings[booking.id] = booking
            self._booking_by_hold[hold_id] = booking.id
            return booking

    def cancel(self, booking_id: int) -> None:
        booking = self._bookings[booking_id]
        with self._locks[booking.show_id]:
            if booking.status != "CONFIRMED":
                raise BookingError("already cancelled")
            for s in booking.seat_ids:
                self._seats[booking.show_id][s] = SeatState()
            booking.status = "CANCELLED"
        # network call with no lock held; status is already CANCELLED, so a second cancel can't refund twice
        self._gateway.refund(booking.amount, f"booking-{booking_id}")

now = [0.0]
gw = FakeGateway()
svc = BookingService({"GOLD": 30000, "SILVER": 20000}, gw, clock=lambda: now[0])
svc.add_show(Show("s1", "Dune", "2025-05-01T18:00",
                  (Seat("A1", "GOLD"), Seat("A2", "GOLD"), Seat("B1", "SILVER"))))
h1 = svc.hold("u1", "s1", ["A1", "A2"])
assert h1.amount == 60000 and svc.available("s1") == ["B1"]
try:
    svc.hold("u2", "s1", ["A2", "B1"]); assert False
except SeatUnavailable as e:
    assert e.args[0] == ["A2"]
assert svc.available("s1") == ["B1"]                      # failed hold changed nothing
now[0] = 601                                              # u1's hold expires
h2 = svc.hold("u2", "s1", ["A2", "B1"])
try:
    svc.confirm(h1.id); assert False
except HoldExpired:
    pass
b = svc.confirm(h2.id)
assert svc.confirm(h2.id) is b and gw.charged == {f"hold-{h2.id}": 50000}   # idempotent
assert svc.available("s1") == ["A1"]
svc.cancel(b.id)
assert svc.available("s1") == ["A1", "A2", "B1"] and gw.refunded == [(f"booking-{b.id}", 50000)]

# 50 users race for overlapping seats: exactly one hold can win, because every
# request contains A2
svc3 = BookingService({"GOLD": 30000}, FakeGateway())
svc3.add_show(Show("s3", "Dune", "2025-05-01T21:00", tuple(Seat(f"A{i}", "GOLD") for i in (1, 2, 3))))
start, winners = threading.Barrier(50), []

def attempt(i):
    start.wait()
    try:
        winners.append(svc3.hold(f"u{i}", "s3", ["A2", "A3"] if i % 2 else ["A1", "A2"]))
    except SeatUnavailable:
        pass

threads = [threading.Thread(target=attempt, args=(i,)) for i in range(50)]
for t in threads: t.start()
for t in threads: t.join(5)
assert len(winners) == 1

# A slow payment doesn't block the show, and its seats can't be stolen meanwhile
class SlowGateway(FakeGateway):
    def __init__(self):
        super().__init__()
        self.entered, self.release = threading.Event(), threading.Event()
    def charge(self, amount, idempotency_key):
        self.entered.set()
        self.release.wait(2)
        return super().charge(amount, idempotency_key)

clock = [0.0]
slow_gw = SlowGateway()
svc4 = BookingService({"GOLD": 30000}, slow_gw, clock=lambda: clock[0])
svc4.add_show(Show("s4", "Dune", "2025-05-02T18:00", (Seat("A1", "GOLD"), Seat("B1", "GOLD"))))
paying = svc4.hold("u1", "s4", ["A1"])
result = []
payer = threading.Thread(target=lambda: result.append(svc4.confirm(paying.id)))
payer.start()
assert slow_gw.entered.wait(2)                 # u1 is now inside the gateway call
assert svc4.hold("u2", "s4", ["B1"]).amount == 30000   # the show's lock is free
clock[0] = 10_000                              # u1's hold has technically expired…
try:
    svc4.hold("u3", "s4", ["A1"]); assert False
# …but an in-flight payment keeps its seat
except SeatUnavailable:
    pass
slow_gw.release.set()
payer.join(2)
assert result and result[0].seat_ids == ("A1",)

# cancel refunds with the show's lock released
class CheckingGateway(FakeGateway):
    def refund(self, amount, key):
        assert not svc5._locks["s5"].locked()
        super().refund(amount, key)

svc5 = BookingService({"GOLD": 30000}, CheckingGateway())
svc5.add_show(Show("s5", "Dune", "2025-05-03T18:00", (Seat("A1", "GOLD"),)))
b5 = svc5.confirm(svc5.hold("u1", "s5", ["A1"]).id)
svc5.cancel(b5.id)
assert svc5._gateway.refunded == [(f"booking-{b5.id}", 30000)]
```

**Follow-ups**
- *Two users click the same seat at the same instant?* The check-and-hold runs under the show's lock; in a DB it's one conditional `UPDATE ... WHERE status = 'AVAILABLE' OR hold expired` and checking the row count.
- *Payment completes after the hold expired?* `confirm` refuses → refund the charge (compensation).
- *Real-time seat map?* Observer → WebSocket push of seat status changes.
- *Different prices for weekends/premium shows?* Pricing strategy takes `(show, seat)`.
- *Why not lock seats when the user opens the seat map?* Browsing users would block real buyers; lock only on explicit selection with a short TTL.

#### Why a lock per show and not per seat?

Per-seat locks give the most concurrency, but a booking usually takes **several** seats, so you'd need to acquire several locks — always in a fixed order (sorted seat IDs) to avoid deadlock — and release them all on every path. A lock per show is coarser but simple, and contention only happens between people booking the **same show**, which is exactly the contention that matters. Start coarse; go finer only if measurement shows the per-show lock is the bottleneck. (In a real multi-server deployment, neither in-process lock is enough — see [the HLD ticket booking chapter](hld-problems.md#problem-ticket-booking-bookmyshow--ticketmaster).)


## Problem: Wallet / payment service

**How often asked:** occasional · **Builds on:** [Problem: Bank transfer without deadlock](#problem-bank-transfer-without-deadlock), [Deadlock, livelock, starvation](#deadlock-livelock-starvation), [Problem: Payment system / digital wallet](hld-problems.md#problem-payment-system--digital-wallet) · A common fintech machine-coding prompt (Paytm, PhonePe).

**Clarify:** users with wallets; top-up; transfer between users; statement (filter, sort); offers (e.g., cashback on a user's first transfer of the day, 5% capped at ₹50); no overdraft; concurrent transfers.

**Entities:** `Wallet(user, balance, lock)` · `Transaction(id, type, from, to, amount, ts)` (append-only ledger) · `Offer` strategy.

**Invariants:** balance ≥ 0; a transfer debits and credits together or not at all; total money changes only by top-ups and cashback; every movement is a transaction.

```python
from dataclasses import dataclass
from datetime import datetime
from enum import Enum, auto
from itertools import count
from threading import Lock, Thread

class TxnType(Enum):
    TOPUP = auto()
    TRANSFER = auto()
    CASHBACK = auto()

class WalletError(Exception): ...

@dataclass(frozen=True)
class Transaction:
    id: int
    type: TxnType
    from_user: str | None
    to_user: str
    amount: int
    ts: datetime

class Wallet:
    def __init__(self, user: str):
        self.user, self.balance, self.lock = user, 0, Lock()

def first_transfer_of_day_cashback(pct: int = 5, cap: int = 5000):
    def offer(service: "WalletService", txn: Transaction) -> int:
        # only earlier transfers count: a concurrent later one may already be in the ledger
        earlier = [t for t in service.transactions
                   if t.type is TxnType.TRANSFER and t.from_user == txn.from_user
                   and t.ts.date() == txn.ts.date() and t.id < txn.id]
        return 0 if earlier else min(cap, txn.amount * pct // 100)
    return offer

class WalletService:
    def __init__(self, offers=(), clock=datetime.now):
        self.wallets: dict[str, Wallet] = {}
        self.transactions: list[Transaction] = []
        self._offers, self._clock = list(offers), clock
        self._ids, self._log_lock = count(1), Lock()

    def create(self, user: str) -> None:
        if user in self.wallets:
            raise WalletError("wallet exists")
        self.wallets[user] = Wallet(user)

    def _record(self, type_, from_user, to_user, amount) -> Transaction:
        with self._log_lock:
            txn = Transaction(next(self._ids), type_, from_user, to_user, amount, self._clock())
            self.transactions.append(txn)
            return txn

    def top_up(self, user: str, amount: int) -> None:
        if amount <= 0:
            raise WalletError("amount must be positive")
        w = self.wallets[user]
        with w.lock:                                   # balance and ledger change together
            w.balance += amount
            self._record(TxnType.TOPUP, None, user, amount)

    def transfer(self, src: str, dst: str, amount: int) -> Transaction:
        if src == dst or amount <= 0:
            raise WalletError("invalid transfer")
        a, b = self.wallets[src], self.wallets[dst]
        # fixed lock order: no deadlock
        first, second = sorted((a, b), key=lambda w: w.user)
        with first.lock, second.lock:
            if a.balance < amount:
                raise WalletError("insufficient balance")
            a.balance -= amount
            b.balance += amount
            txn = self._record(TxnType.TRANSFER, src, dst, amount)
        for offer in self._offers:
            cashback = offer(self, txn)
            if cashback:
                with a.lock:
                    a.balance += cashback
                    self._record(TxnType.CASHBACK, None, src, cashback)
        return txn

    def statement(self, user: str, type_: TxnType | None = None, newest_first: bool = True) -> list[Transaction]:
        rows = [t for t in self.transactions if user in (t.from_user, t.to_user) and (type_ is None or t.type is type_)]
        return sorted(rows, key=lambda t: t.id, reverse=newest_first)

clock = [datetime(2025, 1, 1, 10)]
svc = WalletService([first_transfer_of_day_cashback()], clock=lambda: clock[0])
for u in ("a", "b"):
    svc.create(u)
svc.top_up("a", 100_000)
svc.transfer("a", "b", 20_000)                       # first today → 5% cashback = 1000
svc.transfer("a", "b", 20_000)                       # second today → none
assert svc.wallets["a"].balance == 61_000 and svc.wallets["b"].balance == 40_000
try:
    svc.transfer("b", "a", 10**9); assert False
except WalletError:
    pass
assert [t.type for t in svc.statement("a")] == [TxnType.TRANSFER, TxnType.CASHBACK, TxnType.TRANSFER, TxnType.TOPUP]

svc2 = WalletService()
for u in ("x", "y"):
    svc2.create(u); svc2.top_up(u, 10_000)
def ping(src, dst):
    for _ in range(500):
        try:
            svc2.transfer(src, dst, 7)
        except WalletError:
            pass
ts = [Thread(target=ping, args=p) for p in [("x", "y"), ("y", "x")] * 2]
for t in ts: t.start()
for t in ts: t.join(10)
# conserved, no deadlock
assert svc2.wallets["x"].balance + svc2.wallets["y"].balance == 20_000

# two concurrent first transfers of the day: exactly one gets cashback
svc3 = WalletService([first_transfer_of_day_cashback()], clock=lambda: clock[0])
for u in ("p", "q", "r"):
    svc3.create(u)
svc3.top_up("p", 100_000)
ts = [Thread(target=svc3.transfer, args=("p", d, 20_000)) for d in ("q", "r")]
for t in ts: t.start()
for t in ts: t.join(5)
assert len(svc3.statement("p", TxnType.CASHBACK)) == 1 and svc3.wallets["p"].balance == 61_000
```

**Follow-ups:** idempotency keys on transfer (client retries) · persistence with a double-entry ledger (HLD payment system) · offer engine with multiple rules (Strategy list, priority, stacking rules) · limits (KYC-based daily caps).

#### Why a ledger, and not just balances?

A `balance` field answers "how much do I have?", but not "why?". Every support ticket ("where did my ₹500 go?") and every reconciliation with the bank needs the history. So every movement is a `Transaction` in an append-only ledger, and the balance is a cache of the ledger's sum, updated in the same atomic step. Real systems go further with **double-entry** bookkeeping — every transfer is a debit on one account and a credit on another, so the total across all accounts never changes except for top-ups — described in [Problem: Payment system / digital wallet](hld-problems.md#problem-payment-system--digital-wallet).


## Concurrency interview Q&A

**Q: Does the GIL make Python code thread-safe?**
No. It prevents simultaneous bytecode execution, but threads switch between bytecodes, so compound operations (`x += 1`, check-then-act) still race.

**Q: Threads vs processes vs asyncio for an API that calls 3 external services per request?**
asyncio (or threads): it's I/O-bound. Use `asyncio.gather` to call them concurrently, a semaphore to limit outbound concurrency, and timeouts on each call. Processes only for CPU-heavy work.

**Q: What's a race condition? Give a real-world example.**
Two Kafka consumers (or two retries) processing the same price update; or two requests populating the same cache key. Fix: idempotent writes keyed by ID + version, single-flight for cache fills.

**Q: How do you prevent deadlocks?**
Global lock ordering; hold locks briefly; no I/O or callbacks under a lock; try-lock with timeout + randomized backoff as a fallback.

**Q: Mutex vs semaphore?**
A mutex allows one holder and is meant to be released by the thread that acquired it. A semaphore allows N concurrent holders; used to limit concurrency (pools, outbound calls).

**Q: Why wait on a condition in a `while` loop?**
Spurious wakeups, and another thread can consume the state between the notify and your wakeup. Re-check the predicate.

**Q: `notify` vs `notify_all`?**
`notify` when any one waiter can make progress and all wait for the same predicate. `notify_all` when waiters wait for different predicates (FizzBuzz, RW lock), or when a state change may let several proceed (close/shutdown).

**Q: Optimistic or pessimistic locking for a booking system?**
High contention on the same rows (hot event) → pessimistic or atomic conditional updates. Normal low-contention updates (user profile) → optimistic version checks.

**Q: How do you test concurrent code?**
Start many threads behind a `Barrier` to maximize overlap; assert invariants (counts conserved, no double booking); join with timeouts to detect deadlocks; run many iterations; inject clocks to avoid sleeps; stress tests in CI.

**Q: What is thread starvation, and how did your RW lock avoid it?**
A thread never gets the resource. Writer-preferring: new readers wait while a writer is waiting, so a stream of readers can't block writers forever.

**Q: What's a thread-safe way to lazily initialize something expensive?**
Double-checked locking, or a per-key `Future`/`Event` (single-flight) so only one thread does the work and the others wait for its result.
