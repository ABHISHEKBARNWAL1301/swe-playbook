# Operating systems

Processes, threads, scheduling, memory management, file systems, I/O and IPC.

## Contents

- [Operating systems: processes, threads and scheduling](#operating-systems-processes-threads-and-scheduling)
  - [Programs, processes and threads](#programs-processes-and-threads)
  - [CPU scheduling](#cpu-scheduling)
  - [Interrupts, system calls and priority inversion](#interrupts-system-calls-and-priority-inversion)
  - [Deadlock handling in operating systems](#deadlock-handling-in-operating-systems)
- [Operating systems: memory management](#operating-systems-memory-management)
  - [Virtual memory and paging](#virtual-memory-and-paging)
  - [Page replacement](#page-replacement)
  - [Stack, heap, allocation and garbage collection](#stack-heap-allocation-and-garbage-collection)
  - [Stories from production: memory](#stories-from-production-memory)
- [Operating systems: file systems, I/O and IPC](#operating-systems-file-systems-io-and-ipc)
  - [Files, inodes and links](#files-inodes-and-links)
  - [The page cache and durability](#the-page-cache-and-durability)
  - [I/O models: blocking, non-blocking, multiplexing, async](#io-models-blocking-non-blocking-multiplexing-async)
  - [Inter-process communication (IPC)](#inter-process-communication-ipc)
  - [Memory-mapped files (mmap)](#memory-mapped-files-mmap)
  - [How servers evolved: Apache, Nginx and the event loop](#how-servers-evolved-apache-nginx-and-the-event-loop)

---

## Operating systems: processes, threads and scheduling

Concurrency questions sit on top of operating-system concepts. Campus and SDE1 interviews ask OS directly; SDE2 interviews use it to judge whether your concurrency and performance answers have a solid base. This chapter and the next two cover what's worth knowing — deep where interviews go, brief elsewhere.

### Programs, processes and threads

- A **program** is a file on disk. A **process** is a running instance of it: its own virtual address space (code, data, heap, stack), open files, and at least one thread.
- A **thread** is an execution path inside a process: its own stack and registers, sharing the process's memory and files with sibling threads.
- The OS tracks each process in a **PCB** (process control block): process ID, state, registers, memory mappings, open files, scheduling info.

```text
Process A (own memory)                 Process B (own memory)
┌───────────────────────────┐          ┌──────────────────┐
│ code │ heap │ open files  │          │ code │ heap │ …  │
│ thread 1: stack + regs    │          │ thread 1         │
│ thread 2: stack + regs    │          └──────────────────┘
└───────────────────────────┘
threads in A share A's heap → need locks;   A and B share nothing by default → need IPC
```

| | Process | Thread |
|---|---|---|
| Memory | Isolated | Shared with siblings |
| Create / switch cost | Higher (new address space) | Lower |
| A crash | Kills only that process | Kills the whole process |
| Communication | IPC (pipes, sockets, shared memory) | Shared variables (+ locks) |

**Process states:**

```text
new ──► ready ──(scheduled)──► running ──(exits)──► terminated
          ▲        (preempted)  │
          └─────────────────────┤
          ▲                     │ waits for I/O, lock, sleep
          └──── waiting ◄───────┘   (I/O done → back to ready)
```

**Creating processes (Unix):** `fork()` makes a near-copy of the current process (memory shared **copy-on-write** — pages are only copied when one side writes); `exec()` replaces the copy's program with a new one. Shells run commands with fork + exec.

**User mode vs kernel mode:** your code runs in user mode and can't touch hardware directly. Reading a file, opening a socket or allocating memory needs a **system call**, which switches into the kernel. System calls cost far more than function calls → batching I/O (bigger reads/writes) matters for performance.

**Context switch:** saving one thread's registers and loading another's (plus switching the address space for processes). Microseconds each, plus cache and TLB misses afterwards — which is why thousands of busy threads waste CPU, and why event loops scale better for I/O-heavy servers.

**Zombie and orphan processes** (*asked in campus interviews*): a **zombie** has exited but its parent hasn't read its exit status (`wait()`), so its PCB entry lingers. An **orphan**'s parent died first; it's adopted by `init`/`systemd`, which reaps it.

### CPU scheduling

*Asked in campus/OS rounds; for SDE2 know the trade-offs, not formulas.*

The scheduler decides which **ready** thread runs next. Goals conflict: throughput, low waiting time, fast response for interactive tasks, fairness.

| Algorithm | Rule | Strength | Weakness |
|---|---|---|---|
| FCFS | First come, first served | Simple | Short jobs stuck behind long ones (**convoy effect**) |
| SJF / SRTF | Shortest (remaining) job first | Minimal average waiting time | Needs to know job length; long jobs can **starve** |
| Round robin | Each job gets a time slice (quantum), then goes to the back | Fair, good response time | Slice too small → too many context switches; too big → becomes FCFS |
| Priority | Highest priority first | Expresses importance | Starvation → fix with **aging** (priority rises while waiting) |
| MLFQ | Several queues; jobs that use their whole slice drop to lower priority | Interactive (short-burst) jobs stay responsive without knowing lengths | Tuning |

Real kernels: Linux used **CFS** (Completely Fair Scheduler: picks the task with the least virtual runtime, kept in a red-black tree) from 2007 until Linux 6.6 (2023) switched to **EEVDF**, which keeps CFS's fairness but handles latency-sensitive tasks better.

```python
def fcfs(jobs):
    t, waits = 0, {}
    for name, burst in jobs:
        waits[name] = t
        t += burst
    return waits

def sjf(jobs):                                      # all jobs arrive at time 0
    return fcfs(sorted(jobs, key=lambda j: j[1]))

def round_robin(jobs, quantum):
    remaining = dict(jobs)
    queue, t, finish = [name for name, _ in jobs], 0, {}
    while queue:
        name = queue.pop(0)
        run = min(quantum, remaining[name])
        t += run
        remaining[name] -= run
        if remaining[name]:
            queue.append(name)
        else:
            finish[name] = t
    # waiting = finish - burst
    return {name: finish[name] - burst for name, burst in jobs}

jobs = [("report", 24), ("click", 3), ("keypress", 3)]
avg = lambda w: sum(w.values()) / len(w)
assert avg(fcfs(jobs)) == 17                           # 0, 24, 27 — convoy effect
assert avg(sjf(jobs)) == 3                             # short jobs first: 6, 0, 3
rr = round_robin(jobs, quantum=4)
# interactive jobs answered quickly
assert rr["click"] == 4 and rr["keypress"] == 7
assert avg(rr) < avg(fcfs(jobs))
```

### Interrupts, system calls and priority inversion

*Asked occasionally in OS rounds; priority inversion is a favourite "tell me a story" question.*

**Interrupts.** Hardware signals the CPU that something happened — a network packet arrived, a disk read finished, a timer fired. The CPU pauses what it's doing, runs the kernel's handler, then resumes (or switches to another thread). The **timer interrupt** is what makes preemptive scheduling possible: every few milliseconds the kernel gets control back and can decide whether the running thread has had its turn.

**System calls.** User programs can't touch hardware or other processes' memory directly. To read a file, the program executes a special instruction that **traps into the kernel**:

```text
user mode:   read(fd, buf, 4096)
               │  save registers, switch to kernel mode
kernel mode:   check fd and permissions → copy from page cache (or start disk I/O
               and block this thread) → copy into buf
               │  switch back to user mode, restore registers
user mode:   read() returns the byte count
```

A system call costs far more than a function call (mode switch, cache effects; often hundreds of nanoseconds or more), which is why fast I/O code batches work: one `read` of 64 KB instead of 16 reads of 4 KB, buffered writers, `sendfile` for zero-copy, and newer interfaces like Linux's `io_uring` that submit many operations per call.

**Priority inversion.** A high-priority thread waits for a lock held by a low-priority thread. A medium-priority thread, which needs no lock, preempts the low one — so the high-priority thread is effectively blocked by the medium one, possibly for a long time.

```text
Low:    takes lock ──── preempted by Medium ………………………… releases lock
Medium:                 runs and runs ─────────────►
High:          wants lock ── waits ─────────────────────────────── gets it (too late)
```

The famous case is **Mars Pathfinder (1997)**: on Mars, the lander kept resetting itself. A high-priority bus-management task waited on a mutex held by a low-priority meteorological task, medium-priority communication tasks kept running, and a watchdog saw the high-priority task miss its deadline and reset the system. Engineers reproduced it on Earth and fixed it by remotely turning on **priority inheritance** for that mutex in the VxWorks operating system: while a low-priority thread holds a lock a high-priority thread wants, it temporarily runs at the high priority, so medium tasks can't get in the way.

### Deadlock handling in operating systems

*Campus favourite. The four conditions and prevention by lock ordering are covered in [Concurrency concepts](concurrency.md#concurrency-concepts); here's the classical OS view.*

Four strategies:
1. **Prevention:** make one of the four conditions impossible (e.g., always acquire resources in a fixed order → no circular wait).
2. **Avoidance:** before granting a request, check the system stays in a **safe state** — **Banker's algorithm**.
3. **Detection and recovery:** let deadlocks happen, detect cycles in the wait-for graph, then kill/roll back a victim (what databases do).
4. **Ignore it** ("ostrich algorithm"): most general-purpose OSes do this for application locks — it's the programmer's job.

**Banker's algorithm:** each process declares its maximum need. A state is **safe** if there's some order in which every process can get its remaining need from what's available, finish, and release everything.

```python
def is_safe(available, allocation, maximum):
    need = [[m - a for m, a in zip(mx, al)] for mx, al in zip(maximum, allocation)]
    work, finished, order = list(available), [False] * len(allocation), []
    while len(order) < len(allocation):
        progressed = False
        for i, done in enumerate(finished):
            if not done and all(n <= w for n, w in zip(need[i], work)):
                # process i finishes, releases
                work = [w + a for w, a in zip(work, allocation[i])]
                finished[i], progressed = True, True
                order.append(i)
        if not progressed:
            return False, order
    return True, order

# classic textbook example: 5 processes, 3 resource types
allocation = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
maximum    = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
safe, order = is_safe([3, 3, 2], allocation, maximum)
assert safe and order == [1, 3, 4, 0, 2]
assert not is_safe([0, 0, 0], allocation, maximum)[0]
```
In practice, Banker's algorithm is rarely used — processes can't declare maximum needs in advance. Real systems prevent (lock ordering), detect (databases), or time out.


## Operating systems: memory management

### Virtual memory and paging

Every process believes it has a large, private, contiguous memory starting at address 0. That's **virtual memory**. The OS and CPU translate virtual addresses to physical RAM in fixed-size chunks called **pages** (usually 4 KB).

```text
Process A virtual pages          Page table (per process)        Physical RAM frames
  page 0  ─────────────────────► frame 7                          [frame 0][1][2]…[7: A's page 0]
  page 1  ─────────────────────► frame 2
  page 2  ─────────────────────► "not in RAM" (on disk / not yet loaded) → page fault
```

Why this design:
- **Isolation:** A can't read B's memory — their page tables point to different frames.
- **Overcommit:** programs can be bigger than RAM; untouched pages never need a frame (**demand paging**).
- **Sharing:** read-only pages (shared libraries, `fork`'s copy-on-write pages) map to the same frame in many processes.

**TLB (translation lookaside buffer):** a small CPU cache of recent page translations. Every memory access needs a translation; the TLB makes most of them free. A TLB miss walks the page table (slower). Context switches between processes can flush it — another hidden cost of switching.

**Page fault:** the process touches a page that isn't in RAM. The CPU traps into the kernel, which loads the page (from disk or by zero-filling), updates the page table, and resumes the instruction.
- *Minor fault:* page is in RAM already (e.g., shared) — cheap.
- *Major fault:* must read from disk — milliseconds, a disaster in a hot path.

**Thrashing:** the working set of all running processes doesn't fit in RAM, so the system spends its time swapping pages in and out instead of doing work. Symptoms: high disk I/O, CPU idle, everything slow. Fix: less memory per process, fewer processes, more RAM. Production servers often disable swap entirely and prefer the **OOM killer** stopping a process over slow-motion thrashing.

### Page replacement

When RAM is full and a new page is needed, which page leaves? Same problem as cache eviction ([Problem: LRU cache and LFU cache (with TTL)](lld-problems.md#problem-lru-cache-and-lfu-cache-with-ttl)).

| Policy | Evicts | Note |
|---|---|---|
| FIFO | The oldest loaded page | Simple; suffers **Belady's anomaly** (more frames can cause *more* faults) |
| Optimal (Belady's MIN) | The page used farthest in the future | Impossible in practice (needs the future); the benchmark |
| LRU | The least recently used | Great in practice; exact LRU is too expensive in hardware |
| Clock (second chance) | Circle the frames; skip pages with "referenced" bit set (clearing it) | Cheap LRU approximation real kernels use |

```python
from collections import OrderedDict, deque

def faults_fifo(refs, frames):
    mem, order, faults = set(), deque(), 0
    for p in refs:
        if p not in mem:
            faults += 1
            if len(mem) == frames:
                mem.remove(order.popleft())
            mem.add(p); order.append(p)
    return faults

def faults_lru(refs, frames):
    mem, faults = OrderedDict(), 0
    for p in refs:
        if p in mem:
            mem.move_to_end(p)
        else:
            faults += 1
            if len(mem) == frames:
                mem.popitem(last=False)
            mem[p] = True
    return faults

def faults_optimal(refs, frames):
    mem, faults = set(), 0
    for i, p in enumerate(refs):
        if p in mem:
            continue
        faults += 1
        if len(mem) == frames:
            future = refs[i + 1:]
            victim = max(mem, key=lambda q: future.index(q) if q in future else len(future) + 1)
            mem.remove(victim)
        mem.add(p)
    return faults

refs = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
# Belady's anomaly: more frames, more faults
assert (faults_fifo(refs, 3), faults_fifo(refs, 4)) == (9, 10)
# LRU never has the anomaly
assert faults_lru(refs, 4) <= faults_lru(refs, 3)
# optimal is the lower bound
assert faults_optimal(refs, 3) <= faults_lru(refs, 3)
```

### Stack, heap, allocation and garbage collection

- **Stack:** per thread; function frames (local variables, return addresses) pushed and popped automatically. Fast, limited size → deep recursion causes **stack overflow**.
- **Heap:** objects with dynamic lifetimes. Allocated with `malloc`/`new` (or implicitly in Python/Java); must be freed manually (C/C++) or by a garbage collector.
- **Memory leak:** memory that's no longer needed but still referenced (or never freed). In GC languages, the classic cause is an ever-growing cache or list, or listeners never unsubscribed.
- **Fragmentation:** *internal* — allocated block bigger than requested (wasted inside); *external* — enough total free memory, but not in one contiguous piece.

**Garbage collection approaches:**
- **Reference counting** (CPython's main mechanism): free an object as soon as its count hits zero. Immediate, but can't free **cycles** on its own — CPython adds a cycle-detecting collector.
- **Tracing GC** (Java, Go, .NET): periodically find everything reachable from roots, free the rest. Generational GCs exploit that most objects die young. Can cause **pause times**, which matter for latency-sensitive services.

```python
import gc
import weakref

class Node:
    def __init__(self): self.other = None

a, b = Node(), Node()
a.other, b.other = b, a                     # reference cycle
probe = weakref.ref(a)
# refcounts never reach zero because of the cycle…
del a, b
gc.collect()                                # …the cycle collector frees them
assert probe() is None
```

### Stories from production: memory

- **Copy-on-write surprises with Redis:** Redis saves snapshots (RDB) by calling `fork()`; the child writes the snapshot while the parent keeps serving. Thanks to copy-on-write the fork is cheap — but every page the parent modifies during the snapshot gets copied. On a write-heavy instance, memory use can approach double, and if the box runs out, the OOM killer strikes. That's why Redis docs recommend leaving memory headroom and why some deployments snapshot from replicas.
- **GC pauses driving a language change:** Discord's 2020 post "Why Discord is switching from Go to Rust" describes a service (tracking which messages each user has read) whose latency spiked every two minutes: Go's runtime forced a garbage collection at least that often, and each one had to scan a very large in-memory LRU cache. Rewriting it in Rust (no GC, memory freed deterministically) removed the spikes. The general lesson: large, long-lived in-memory caches and tracing GCs can fight each other.


## Operating systems: file systems, I/O and IPC

### Files, inodes and links

*Asked occasionally (hard vs soft links is a campus favourite).*

- On Unix file systems, a file's metadata (size, owner, permissions, timestamps, pointers to data blocks) lives in an **inode**. A **directory** is just a table mapping names → inode numbers.
- **Hard link:** another name pointing to the **same inode**. Deleting one name doesn't delete the data until the last link is gone. Can't span file systems or point to directories.
- **Soft (symbolic) link:** a small file containing a **path**. Breaks if the target moves; can point anywhere, including directories.
- **Journaling** (ext4, XFS, NTFS): metadata changes are written to a journal first, so a crash mid-update doesn't corrupt the file system — the same write-ahead idea databases use ([How a write is made durable: WAL](databases.md#how-a-write-is-made-durable-wal)).

### The page cache and durability

Reads and writes normally go through the kernel's **page cache** in RAM:
- `write()` returning successfully means the data is in the page cache — **not** that it's on disk. A power cut can lose it.
- `fsync()` forces it to stable storage. Databases call it at commit (that's the durability in ACID); it's slow (milliseconds on SSDs, more on network disks), which is why databases batch commits (group commit).
- Reading a file twice is fast the second time — it's served from the page cache. Kafka deliberately relies on this: it writes to the file system and lets the OS cache recent data, so consumers reading near the tail are served from memory.

```python
import os
import tempfile

path = os.path.join(tempfile.mkdtemp(), "ledger.log")
with open(path, "ab") as f:
    f.write(b"txn 42 committed\n")
    f.flush()                    # Python buffer → kernel page cache
    os.fsync(f.fileno())         # page cache → disk: now it survives a power cut
assert open(path, "rb").read() == b"txn 42 committed\n"
```

### I/O models: blocking, non-blocking, multiplexing, async

*Asked often in backend interviews — it's the foundation of how servers handle many connections.*

| Model | What happens | Used by |
|---|---|---|
| **Blocking** | `recv()` puts the thread to sleep until data arrives | Thread-per-connection servers |
| **Non-blocking** | `recv()` returns immediately with "nothing yet" (`EAGAIN`) — you'd have to poll in a loop | Building block for the next one |
| **I/O multiplexing** | One call waits on **many** sockets: "tell me which ones are ready" (`select`, `poll`, Linux **`epoll`**, BSD/macOS **`kqueue`**) | Nginx, Redis, Node.js (libuv), Python asyncio, Netty |
| **Async I/O** | Submit the operation; the kernel completes it and notifies you (Linux **`io_uring`**, Windows IOCP) | High-performance storage and networking |

**Why `epoll` beat `select`:** `select` hands the kernel the whole list of sockets on every call (O(n) per call, and a 1,024-descriptor limit). `epoll` registers interest once and returns only the ready sockets — cost scales with **activity**, not with the number of connections. That change is what made one machine able to hold hundreds of thousands of mostly-idle connections (chat, push notifications).

An event loop with Python's `selectors` (which uses `epoll`/`kqueue` underneath):

```python
import selectors
import socket

sel = selectors.DefaultSelector()            # epoll on Linux, kqueue on macOS
pairs = [socket.socketpair() for _ in range(3)]
for server_side, _client in pairs:
    server_side.setblocking(False)
    sel.register(server_side, selectors.EVENT_READ)

pairs[0][1].sendall(b"ping-0")               # only two "clients" send anything
pairs[2][1].sendall(b"ping-2")

handled = []
for key, _mask in sel.select(timeout=1):     # ONE wait call covers every connection
    data = key.fileobj.recv(1024)
    key.fileobj.sendall(data.upper())         # echo back
    handled.append(data)

# idle connection 1 cost nothing
assert sorted(handled) == [b"ping-0", b"ping-2"]
assert pairs[0][1].recv(1024) == b"PING-0"
for a, b in pairs:
    sel.unregister(a); a.close(); b.close()
```

**Zero-copy (`sendfile`):** sending a file over a socket normally copies disk → kernel → user buffer → kernel socket buffer. `sendfile()` lets the kernel move it directly. Kafka uses this to serve consumers efficiently, and web servers use it for static files.

### Inter-process communication (IPC)

*Know the options and when each fits; details rarely asked.*

| Mechanism | What | Typical use |
|---|---|---|
| **Pipe** | One-way byte stream between related processes (`ls \| grep`) | Shell pipelines, parent ↔ child |
| **Named pipe (FIFO)** | A pipe with a file-system name; unrelated processes can use it | Simple local producer/consumer |
| **Unix domain socket** | Socket API on one machine, no network stack overhead | Postgres/Docker/local daemons, sidecars |
| **TCP socket** | Communication across machines | Everything distributed |
| **Shared memory** | Same physical pages mapped into several processes — fastest, needs your own synchronization | High-performance data exchange, Python `multiprocessing.shared_memory` |
| **Message queue (OS-level)** | Kernel-managed queue of messages | Legacy/embedded; in distributed systems you use a broker instead |
| **Signal** | A tiny notification (`SIGTERM`, `SIGKILL`, `SIGINT`) | Shutdown, reload config |

**Signals and graceful shutdown** (asked in backend interviews): Kubernetes and most process managers send `SIGTERM`, wait a grace period (30 s by default in Kubernetes), then send `SIGKILL` (which can't be caught). Your server should handle `SIGTERM`: stop accepting new work, finish in-flight requests, close connections, exit.

```python
import os

# one-way channel (parent → child in real use)
r, w = os.pipe()
os.write(w, b"job:42\n")
os.close(w)
assert os.read(r, 100) == b"job:42\n"
os.close(r)
```

### Memory-mapped files (mmap)

*Asked occasionally, usually as "how does a database or Kafka read files fast?" or "what's mmap?".*

`mmap` maps a file into the process's address space. After that, reading `data[1000]` is a plain memory access: if the page isn't in memory yet, a **page fault** makes the kernel load it from the page cache or disk. Writes go to the page in memory and the kernel writes them back later (or when you call `msync`).

```python
import mmap
import os
import tempfile

path = os.path.join(tempfile.mkdtemp(), "data.bin")
with open(path, "wb") as f:
    f.write(b"hello world")

with open(path, "r+b") as f, mmap.mmap(f.fileno(), 0) as data:
    assert data[:5] == b"hello"                 # a read is a memory access
    data[:5] = b"HELLO"                         # a write changes the page in memory
    # msync: write the dirty page back to the file
    data.flush()

with open(path, "rb") as f:
    assert f.read() == b"HELLO world"
```

**Why use it**
- No copy from the kernel into your own buffer — you read the page cache directly — and no `read()` system call per access.
- Random access into a big file looks like indexing an array; the OS loads only the pages you touch.
- Two processes mapping the same file with `MAP_SHARED` see each other's writes: a fast form of shared memory.
- Real uses: Kafka's offset index files, LMDB, SQLite (optionally), and many search-index formats.

**Why databases are wary of it**
- You don't control **when** dirty pages are written back or **which** pages get evicted — the OS decides, which makes crash-safe transactions hard to reason about.
- I/O errors show up as a signal (SIGBUS) on a memory access instead of an error code from `read()`.
- The 2022 paper "Are You Sure You Want to Use MMAP in Your Database Management System?" (Crotty, Leis, Pavlo) argues these problems are why most serious databases manage their own buffer pool instead. MongoDB's original storage engine was mmap-based and was replaced by WiredTiger, which has its own cache.

### How servers evolved: Apache, Nginx and the event loop

In the early 2000s the dominant web server, Apache, typically handled each connection with its own process or thread. That works until thousands of slow clients (mobile networks, keep-alive connections) tie up thousands of processes, each with its own memory — the **C10K problem**. Nginx (first released in 2004) took the event-driven approach: a few worker processes, each running an `epoll`/`kqueue` loop over thousands of non-blocking connections. Memory per connection dropped dramatically, which is why Nginx became the default reverse proxy in front of application servers. Node.js (2009) brought the same model to application code, and Python's asyncio, Java's Netty and Go's runtime scheduler all build on it.
