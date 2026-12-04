# Distributed systems and messaging

Consistency, consensus, distributed transactions and locks, plus messaging and stream processing.

## Contents

- [Distributed systems core](#distributed-systems-core)
  - [Why distributed is hard](#why-distributed-is-hard)
  - [CAP and PACELC](#cap-and-pacelc)
  - [Consistency models (strong → weak)](#consistency-models-strong--weak)
  - [Quorums](#quorums)
  - [Consensus and leader election](#consensus-and-leader-election)
  - [Time and ordering](#time-and-ordering)
  - [Unique ID generation](#unique-id-generation)
  - [Distributed transactions](#distributed-transactions)
  - [Distributed locks](#distributed-locks)
  - [Failure detection and membership](#failure-detection-and-membership)
  - [Exactly-once — the honest answer](#exactly-once--the-honest-answer)
  - [Backpressure](#backpressure)
  - [Coordinating concurrent work across servers](#coordinating-concurrent-work-across-servers)
  - [Papers that shaped this chapter](#papers-that-shaped-this-chapter)
- [Messaging and stream processing](#messaging-and-stream-processing)
  - [Why asynchronous messaging](#why-asynchronous-messaging)
  - [Queue vs log](#queue-vs-log)
  - [Kafka internals](#kafka-internals)
  - [RabbitMQ and SQS](#rabbitmq-and-sqs)
  - [Delivery semantics and ordering](#delivery-semantics-and-ordering)
  - [Failure handling patterns](#failure-handling-patterns)
  - [Event-driven patterns](#event-driven-patterns)
  - [Stream processing](#stream-processing)

---

## Distributed systems core

### Why distributed is hard

On one machine, a function call either returns or throws. Across a network, a request can:

```text
Client ──request──► Server
  1. lost on the way               → server never saw it
  2. server crashed while working  → maybe half done
  3. server did it, reply lost     → work done, client thinks it failed
  4. server is just slow (GC pause, overload) → reply comes after the client gave up
```
From the client's side, **all four look identical: a timeout.** You can't tell "slow" from "dead", and you don't know whether the action happened. Add clocks that disagree between machines and nodes that pause unpredictably — that's why distributed systems need retries **plus** idempotency, timeouts, replication, consensus, and careful ordering.

### CAP and PACELC

**CAP** stands for Consistency, Availability and Partition tolerance.
- **P (partition tolerance):** the system keeps running when the network splits replicas so they can't talk to each other. Networks *will* drop messages, so any distributed system has to tolerate partitions. **P isn't optional**, which is why "pick 2 of 3" is misleading: CA only exists on a single node.

So the real question is what happens **during** a partition. Each side must choose:
- **C (consistency):** refuse requests that might return stale or conflicting data, or
- **A (availability):** keep answering, accepting that sides may disagree for a while.

```text
            ┌──── partition ────┐
 Mumbai replica      ✂       Frankfurt replica
 user buys the last seat     another user buys the SAME last seat?

 CP system: Frankfurt refuses to sell until it can talk to Mumbai (unavailable, but correct)
 AP system: both sell (available) → double-booked seat must be fixed later
```

- **CP choices:** bank balances, seat booking, inventory decrement, leader election, configuration (etcd, ZooKeeper, Spanner, most SQL setups).
- **AP choices:** social feeds, likes, product catalog, shopping cart, DNS, presence (Cassandra/Dynamo-style stores, caches).
- Without a partition you can have both — CAP only describes behaviour **during** one.

**PACELC** adds the everyday trade-off: **if P**artition → A or C; **E**lse (normal operation) → **L**atency or **C**onsistency. Even with a healthy network, strong consistency means waiting for other replicas (slower); eventual consistency answers from the nearest copy (faster).

Real systems mix both per feature — e.g., a shopping cart can be AP (the Dynamo paper's example), while the payment step must be CP.

### Consistency models (strong → weak)

Example: Asha updates her bio from "A" to "B". What may readers see?

| Model | Guarantee | In the example |
|---|---|---|
| **Linearizable (strong)** | Behaves like a single copy; once a write completes, every later read sees it | Everyone sees "B" right after Asha's save returns |
| **Sequential** | Everyone sees all writes in the same order (maybe delayed) | Readers may see "A" for a moment, but never "B" then "A" |
| **Causal** | If write 2 depended on write 1, everyone sees 1 before 2 | A reply to Asha's post never appears before the post |
| **Read-your-writes** | You always see your own writes | Asha sees "B"; others may still see "A" |
| **Monotonic reads** | You never see older data after newer | Once Ravi sees "B" he never sees "A" again |
| **Eventual** | If writes stop, all replicas converge | Some readers see "A" for a few seconds, then "B" |

Stronger = simpler to reason about, but slower and less available. Choose per feature: strong for money and inventory; read-your-writes for profile edits; eventual for likes and feeds.

### Quorums

With **N** replicas, a write waits for **W** acknowledgements and a read asks **R** replicas.

**If R + W > N, every read overlaps every successful write** in at least one replica, so the read can return the newest value (picked by version number).

```text
N = 3: replicas {A, B, C}
W = 2: a write succeeded on some 2 of 3  → e.g., {A, B}
R = 2: a read asks some 2 of 3           → e.g., {B, C}
Any 2 of 3 and any other 2 of 3 must share at least one replica → the read sees the new version.
```

| Setting | Behaviour |
|---|---|
| N=3, W=2, R=2 | Balanced; survives 1 replica down for both reads and writes |
| N=3, W=3, R=1 | Fast reads; writes fail if any replica is down |
| N=3, W=1, R=1 | Fastest, always available, **may read stale data** (R+W = 2 ≤ 3) |

```python
import itertools

class QuorumStore:
    def __init__(self, n=3):
        self.replicas = [dict() for _ in range(n)]          # key -> (version, value)
        self.version = 0

    # replicas that accepted the write
    def write(self, key, value, replica_ids):
        self.version += 1
        for i in replica_ids:
            self.replicas[i][key] = (self.version, value)

    def read(self, key, replica_ids):
        answers = [self.replicas[i].get(key, (0, None)) for i in replica_ids]
        return max(answers)[1]                              # newest version wins

n, w, r = 3, 2, 2
always_fresh = True
for write_set in itertools.combinations(range(n), w):
    for read_set in itertools.combinations(range(n), r):
        s = QuorumStore(n)
        s.write("x", "old", range(n))
        s.write("x", "new", write_set)
        always_fresh &= s.read("x", read_set) == "new"
# R + W > N: every combination reads "new"
assert always_fresh

s = QuorumStore(3)
s.write("x", "old", range(3))
s.write("x", "new", [0])                                     # W = 1
# R = 1: R + W = 2 ≤ 3 → stale read possible
assert s.read("x", [1]) == "old"
```

Caveats: concurrent writes, failed partial writes and "sloppy" quorums (writes accepted by stand-in nodes during failures) weaken the guarantee in practice — quorums alone aren't full linearizability.

### Consensus and leader election

**Consensus** = several nodes agreeing on a value (who is leader? what's the next log entry?) even if some crash or messages are lost. It's what makes etcd, ZooKeeper, Consul, Kafka's KRaft controller and CockroachDB/Spanner possible.

**Raft in plain words:**

```text
Roles: one LEADER, the rest FOLLOWERS. Time is divided into numbered TERMS.

Normal operation:
  client → leader: "set x = 5"
  leader appends to its log, sends AppendEntries to followers
  once a MAJORITY (3 of 5) have it → entry is COMMITTED → leader applies it and replies to client
  followers apply committed entries in the same order → identical state machines

Leader dies:
  followers stop receiving heartbeats → after a random timeout (150–300 ms) one becomes CANDIDATE
  candidate: term = term + 1, asks others "vote for me"
  a node votes once per term, and only for a candidate whose log is at least as up to date as its own
  majority of votes → new LEADER; random timeouts make split votes rare
```

- **Majority quorum:** 3 nodes tolerate 1 failure, 5 tolerate 2, 7 tolerate 3. Use odd numbers (4 nodes tolerate only 1, like 3).
- A minority side of a partition **cannot** elect a leader or commit → no split brain, but that side is unavailable (CP).
- **Leases:** a leader holds a time-limited lease and must renew it; if it can't reach a majority, it steps down.
- **In interviews:** don't implement Raft — say "use etcd/ZooKeeper for leader election, configuration and distributed locks", and know *why* they need a majority.

### Time and ordering

**Why wall clocks can't order events across machines:** clocks drift (milliseconds per hour), NTP corrections make them jump backwards, VMs pause. Machine A writes at "12:00:00.010", machine B at "12:00:00.005", but B's write actually happened later — last-write-wins by timestamp would keep the wrong one.

**Lamport clocks — an order consistent with cause and effect:**

```text
Each node keeps a counter.
- before any local event: counter += 1
- when sending: attach counter
- when receiving a message with counter c: counter = max(counter, c) + 1
If event X caused Y, then L(X) < L(Y). (The reverse isn't guaranteed.)
```

**Vector clocks — detect concurrent updates:** each node keeps a counter **per node**. Comparing two vectors tells you whether one update happened before the other, or whether they're **concurrent** (a real conflict to merge).

```python
def compare(a: dict, b: dict) -> str:
    nodes = set(a) | set(b)
    a_le_b = all(a.get(n, 0) <= b.get(n, 0) for n in nodes)
    b_le_a = all(b.get(n, 0) <= a.get(n, 0) for n in nodes)
    if a_le_b and b_le_a:
        return "equal"
    if a_le_b:
        return "a happened before b"
    if b_le_a:
        return "b happened before a"
    return "concurrent (conflict)"

def bump(clock: dict, node: str) -> dict:
    return {**clock, node: clock.get(node, 0) + 1}

# cart created in Mumbai       {mumbai: 1}
v0 = bump({}, "mumbai")
# item added in Mumbai          {mumbai: 2}
v1 = bump(v0, "mumbai")
# item added in Frankfurt from v0 {mumbai: 1, frankfurt: 1}
v2 = bump(v0, "frankfurt")
assert compare(v0, v1) == "a happened before b"
# neither saw the other → merge (e.g., union of items)
assert compare(v1, v2) == "concurrent (conflict)"
merged = bump({n: max(v1.get(n, 0), v2.get(n, 0)) for n in set(v1) | set(v2)}, "mumbai")
assert compare(v1, merged) == "a happened before b" and compare(v2, merged) == "a happened before b"
```

**Practical answer in system design:** don't rely on clocks for correctness. Get ordering from **one sequencer per entity**: a database sequence, a per-conversation counter, or a Kafka partition (all events for one key go through one ordered log). Google Spanner is the exception: it uses atomic clocks/GPS to bound clock error (TrueTime) and waits out that uncertainty at commit.

### Unique ID generation

Requirements usually: unique across many servers, fast, no single bottleneck, ideally **sortable by time** (great for B-tree indexes and "latest first" queries), compact.

| Option | How | Pros | Cons |
|---|---|---|---|
| DB auto-increment | One counter | Simple, ordered, compact | One DB is a bottleneck/SPOF; exposes business volume |
| Auto-increment with step | Shard i issues i, i+N, i+2N | No coordination | Changing N is painful |
| **UUIDv4** | 122 random bits | No coordination at all | 16 bytes; random → scattered B-tree inserts; not sortable |
| **UUIDv7 / ULID** | 48-bit ms timestamp + random bits | No coordination, time-sortable | 16 bytes |
| **Snowflake** | 64-bit: timestamp + machine + sequence | Compact, time-sortable, no coordination per ID | Machine IDs must be unique; clock rollback handling |
| Range allocation (ticket server) | Each server leases a block of 10,000 IDs | Compact, mostly ordered | Extra service; gaps when a server dies |

**Snowflake layout (64 bits):**

```text
┌──────┬───────────────────────────┬──────────────────┬─────────────────────┐
│ sign │ 41 bits: ms since a       │ 10 bits:         │ 12 bits: sequence   │
│ (0)  │ custom epoch (~69 years)  │ machine id (1024)│ (4096 per ms)       │
└──────┴───────────────────────────┴──────────────────┴─────────────────────┘
```

```python
import threading

class Snowflake:
    EPOCH = 1_704_067_200_000          # 2024-01-01 in ms (custom epoch)

    def __init__(self, machine_id: int, clock_ms):
        if not 0 <= machine_id < 1024:
            raise ValueError("machine id must fit in 10 bits")
        self.machine_id, self.clock_ms = machine_id, clock_ms
        self.last_ms, self.sequence = -1, 0
        self.lock = threading.Lock()

    def next_id(self) -> int:
        with self.lock:
            now = self.clock_ms()
            if now < self.last_ms:
                raise RuntimeError("clock moved backwards; refusing to generate duplicate IDs")
            if now == self.last_ms:
                self.sequence = (self.sequence + 1) & 0xFFF
                # 4096 IDs used this ms → wait for next ms
                if self.sequence == 0:
                    while now <= self.last_ms:
                        now = self.clock_ms()
            else:
                self.sequence = 0
            self.last_ms = now
            return ((now - self.EPOCH) << 22) | (self.machine_id << 12) | self.sequence

    @staticmethod
    def parse(id_: int) -> dict:
        return {"ms": (id_ >> 22) + Snowflake.EPOCH, "machine": (id_ >> 12) & 0x3FF, "seq": id_ & 0xFFF}

t = [1_746_000_000_000]
gen_a, gen_b = Snowflake(1, lambda: t[0]), Snowflake(2, lambda: t[0])
ids = [gen_a.next_id() for _ in range(3)] + [gen_b.next_id()]
t[0] += 1
later = gen_a.next_id()
# unique + time-ordered
assert len(set(ids)) == 4 and ids[:3] == sorted(ids[:3]) and later > max(ids)
assert Snowflake.parse(ids[3]) == {"ms": 1_746_000_000_000, "machine": 2, "seq": 0}
t[0] -= 5
try:
    gen_a.next_id(); assert False
except RuntimeError:
    pass
```

### Distributed transactions

**The problem:** placing an order touches three services, each with its own database:

```text
Order service: create order   →   Inventory service: reserve items   →   Payment service: charge card
```
There's no single database transaction spanning them. If payment fails after inventory was reserved, who un-reserves it?

**Option 1 — Two-phase commit (2PC):**

```text
Coordinator → all: "PREPARE"   each participant writes the change durably, locks rows, votes YES/NO
all YES     → all: "COMMIT"    (any NO → "ABORT")
```
- Atomic across participants.
- **Blocking:** if the coordinator crashes after PREPARE, participants hold locks until it recovers. Slow (multiple round trips, locks held across the network); every participant must support it.
- Used *inside* distributed databases (Spanner, CockroachDB), rarely between microservices.

**Option 2 — Saga:** a sequence of **local** transactions; if a step fails, run **compensating actions** for the completed steps in reverse.

```text
1. Order: create (PENDING)      compensate: mark CANCELLED
2. Inventory: reserve items     compensate: release items
3. Payment: charge card    ✗ fails
→ run compensations: release items → cancel order
```
- **Orchestration:** one orchestrator (a state machine — Temporal, AWS Step Functions, or your own service) calls each step and the compensations. Easy to see and monitor. **Prefer this in interviews.**
- **Choreography:** services react to each other's events (`OrderCreated` → inventory reserves → `ItemsReserved` → payment charges…). Loosely coupled, but the flow is spread across services and hard to follow.
- **No isolation:** others can see intermediate states (an order PENDING with items reserved) → model them explicitly with statuses.
- Compensations must be **idempotent** and should not fail permanently (refunds retry until they succeed).

```python
class SagaFailed(Exception): ...

def run_saga(steps):
    """steps: list of (name, action, compensation). Runs compensations in reverse on failure."""
    done, log = [], []
    for name, action, compensate in steps:
        try:
            action()
            log.append(f"done {name}")
            done.append((name, compensate))
        except Exception as exc:
            log.append(f"failed {name}: {exc}")
            for prev_name, comp in reversed(done):
                comp()
                log.append(f"compensated {prev_name}")
            raise SagaFailed(log) from exc
    return log

state = {"order": None, "reserved": 0, "charged": 0}

def charge_card():
    raise RuntimeError("card declined")

steps = [
    ("create_order", lambda: state.update(order="PENDING"), lambda: state.update(order="CANCELLED")),
    ("reserve_items", lambda: state.update(reserved=2), lambda: state.update(reserved=0)),
    ("charge_card", charge_card, lambda: state.update(charged=0)),
]
try:
    run_saga(steps); assert False
except SagaFailed as e:
    log = e.args[0]
assert log == ["done create_order", "done reserve_items", "failed charge_card: card declined",
               "compensated reserve_items", "compensated create_order"]
assert state == {"order": "CANCELLED", "reserved": 0, "charged": 0}
```

**Option 3 — Transactional outbox (fixes the "dual write" problem):**

The order service must save the order **and** publish `OrderCreated` to Kafka. Doing these as two separate steps breaks:

```text
save to DB ✓ → crash → publish never happens    → inventory never hears about the order
publish ✓   → DB write fails                     → ghost event for an order that doesn't exist
```

Fix: write the event into an **outbox table in the same database transaction** as the business change; a separate relay publishes outbox rows to Kafka.

```text
BEGIN
  INSERT INTO orders …
  INSERT INTO outbox (event_type, payload) VALUES ('OrderCreated', '{…}')
COMMIT                      ← both or neither

Relay (polls the outbox, or reads the WAL via CDC/Debezium) → publishes to Kafka → marks rows sent
```
The relay can crash after publishing but before marking a row sent → it publishes again → consumers must be **idempotent** (dedupe by event ID).

```python
import json
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE orders (id INTEGER PRIMARY KEY, status TEXT);
CREATE TABLE outbox (id INTEGER PRIMARY KEY, event TEXT, payload TEXT, published INTEGER DEFAULT 0);
""")
broker: list[dict] = []

def place_order(order_id: int, fail_midway=False):
    with db:                                            # one transaction
        db.execute("INSERT INTO orders VALUES (?, 'PLACED')", (order_id,))
        if fail_midway:
            raise RuntimeError("crash before commit")
        db.execute("INSERT INTO outbox (event, payload) VALUES ('OrderCreated', ?)",
                   (json.dumps({"order_id": order_id}),))

def relay_once():
    for row_id, event, payload in db.execute("SELECT id, event, payload FROM outbox WHERE published = 0").fetchall():
        # publish
        broker.append({"event_id": row_id, "type": event, **json.loads(payload)})
        with db:
            db.execute("UPDATE outbox SET published = 1 WHERE id = ?", (row_id,))

place_order(1)
try:
    place_order(2, fail_midway=True)
except RuntimeError:
    pass
relay_once()
# order 2 rolled back…
assert db.execute("SELECT id FROM orders").fetchall() == [(1,)]
# …and no ghost event
assert broker == [{"event_id": 1, "type": "OrderCreated", "order_id": 1}]
```

**Change data capture (CDC):** instead of polling, read the database's replication log (Postgres logical decoding, MySQL binlog) and turn every committed row change into an event (Debezium → Kafka). Use it to update caches, search indexes and analytics without any dual writes in application code.

### Distributed locks

**When:** only one worker across many machines may do something at a time — run tonight's billing job, rebuild one cache key, process one user's ledger.

**Redis lock, done right:**

```text
acquire:  SET lock:billing <random-token> NX PX 30000      (only if absent; auto-expires in 30 s)
work…
release:  delete the key ONLY IF its value is still my token   (Lua script, atomic)
          — otherwise I might delete a lock someone else acquired after mine expired
```

**The deep problem — a lock holder can pause:**

```text
Worker A acquires lock (expires at T+30s)
Worker A: long GC pause / VM freeze for 40 s ...........................
                         T+30s: lock expires → Worker B acquires it, writes data
Worker A wakes up, still believes it holds the lock, writes data  ✗ both wrote
```
No lock service can stop A from waking up late. The **storage** must reject A.

**Fencing tokens:** the lock service hands out a number that **increases** with every acquisition. Every write carries it; the storage remembers the highest token seen and rejects older ones.

```python
class LockService:
    def __init__(self):
        self.token, self.holder, self.expires = 0, None, 0.0

    def acquire(self, who, now, ttl=30):
        if self.holder is None or now >= self.expires:
            self.token += 1
            self.holder, self.expires = who, now + ttl
            return self.token
        return None

class Storage:
    def __init__(self):
        self.highest_token, self.value = 0, None

    def write(self, value, token):
        if token < self.highest_token:
            raise PermissionError(f"stale fencing token {token} < {self.highest_token}")
        self.highest_token, self.value = token, value

locks, storage = LockService(), Storage()
token_a = locks.acquire("A", now=0)          # token 1
# A pauses for 40 s; its lock expires; B takes over
token_b = locks.acquire("B", now=35)         # token 2
storage.write("written by B", token_b)
try:
    storage.write("written by A (late)", token_a)
    assert False
except PermissionError:
    pass
assert storage.value == "written by B"
```

- ZooKeeper (zxid) and etcd (revision) give you fencing-friendly numbers naturally; prefer them for correctness-critical locks.
- **Even better: avoid the lock.** Use a unique constraint, a conditional update (`UPDATE … WHERE status = 'PENDING'`), or route all work for a key to one consumer (a Kafka partition).

### Failure detection and membership

**Heartbeats:** every node sends "I'm alive" every second; miss N in a row → considered dead.
- Timeout too short → false alarms (GC pause = "dead") → needless failovers and data movement.
- Too long → slow reaction to real failures.
- **Phi-accrual detectors** (Cassandra, Akka) adapt to observed heartbeat timing and output a suspicion level instead of a yes/no.

**Gossip:** in large clusters, nodes don't all ping each other (N² messages). Instead each node periodically swaps its membership list ("who's alive, with which heartbeat counter") with a few **random** peers. Information spreads like a rumour — the whole cluster learns about a change in O(log N) rounds. Used by Cassandra, Consul, Redis Cluster.

```python
import random

def gossip_rounds(n_nodes: int, fanout: int = 2, seed: int = 0) -> int:
    rng = random.Random(seed)
    informed = {0}                                   # node 0 notices "node 99 is down"
    rounds = 0
    while len(informed) < n_nodes:
        rounds += 1
        for node in list(informed):
            informed.update(rng.sample(range(n_nodes), fanout))
    return rounds

r1k, r100k = gossip_rounds(1_000), gossip_rounds(100_000)
# 100× more nodes, only a few more rounds
assert r1k < 15 and r100k < 25 and r100k - r1k < 10
```

### Exactly-once — the honest answer

Messages and requests cross unreliable networks, so delivery can only be:
- **At-most-once:** send and never retry → may be **lost**.
- **At-least-once:** retry until acknowledged → may be **duplicated** (the ack was lost, not the message).

"Exactly-once delivery" over a network is impossible in general. What systems really provide is **exactly-once *effect***:

```text
at-least-once delivery  +  idempotent processing  =  effectively exactly once

Consumer receives "charge order 42" (event_id e-77):
  INSERT INTO processed_events(event_id) VALUES ('e-77')   ← unique constraint
    duplicate key? → already handled → ack and skip
    otherwise      → do the work in the SAME transaction → commit → ack
```
- Kafka's "exactly-once semantics" works **within Kafka**: an idempotent producer (dedups retries) plus transactions that atomically write output records and commit consumer offsets. The moment you call an external system (send an email, charge a card), you're back to at-least-once + idempotency.
- **Interview line:** "Delivery is at-least-once; I make every consumer idempotent with a dedup key, so the effect happens exactly once."

### Backpressure

When a producer is faster than a consumer, work piles up somewhere:

```text
API (5,000 req/s) ──► queue ──► workers (3,000 jobs/s)
                       grows by 2,000/s → after an hour: 7.2M jobs, memory full or hours of lag
```

Options — choose deliberately:
- **Buffer (bounded):** absorb short spikes; when full, apply one of the below.
- **Slow the producer:** block or return 429/503 so clients back off (with `Retry-After`).
- **Shed load:** drop low-priority work (analytics events) to protect high-priority work (payments).
- **Scale consumers:** autoscale workers on queue depth/lag (up to the partition count for Kafka).

An **unbounded** queue isn't a solution — it just moves the failure to memory exhaustion and turns a short spike into hours of latency.

### Coordinating concurrent work across servers

In-process locks protect memory **inside one process**. Production runs many processes on many machines, so shared state needs coordination in a shared system. The techniques are spread across this book; this table is the one-page summary. Thread-level locking inside one process is in the [LLD guide's concurrency chapters](concurrency.md#concurrency-what-gets-asked).

| Problem | First choice | Fallback / when the first doesn't fit | Details |
|---|---|---|---|
| Two requests decrement the same counter or stock | Atomic conditional update: `UPDATE … SET qty = qty - 1 WHERE id = ? AND qty > 0` | `SELECT … FOR UPDATE`, or a version column (optimistic) | [Isolation levels and anomalies](databases.md#isolation-levels-and-anomalies) |
| Two users claim the same seat / username / slot | Unique constraint or conditional update — the database decides | Short-lived hold with expiry | [Problem: Ticket booking (BookMyShow / Ticketmaster)](hld-problems.md#problem-ticket-booking-bookmyshow--ticketmaster) |
| Many workers taking jobs from one table | `SELECT … FOR UPDATE SKIP LOCKED` | A real queue (SQS, Kafka) | [Problem: Distributed job scheduler (cron at scale)](hld-problems.md#problem-distributed-job-scheduler-cron-at-scale) |
| All updates for one entity must apply in order | Single writer per key (Kafka partition by entity ID) | Version numbers; consumers ignore older versions | [Delivery semantics and ordering](#delivery-semantics-and-ordering) |
| Very hot counter (likes, stock in a flash sale) | Redis atomic op / Lua script | Sharded counters, write-back to the DB | [Problem: Distributed counter (likes, views)](hld-problems.md#problem-distributed-counter-likes-views) |
| Only one instance may run a task (cron, leader-only work) | Leader election / lease in etcd or ZooKeeper | Redis lock **with fencing tokens** | [Distributed locks](#distributed-locks) |
| Client retries must not repeat a side effect | Idempotency key stored with a unique constraint | Dedup table for consumers | [Idempotency](api-design.md#idempotency) |

**Interview question — your in-process lock works locally, but double bookings happen in production. Why?** Production runs several workers or containers, and each has its own lock. Move the guarantee to shared state: a conditional update or unique constraint in the database, or a distributed lock with fencing tokens.

### Papers that shaped this chapter

You don't need to have read these, but knowing what each contributed makes the concepts stick — and interviewers enjoy it when you can say where an idea came from.

| Paper | Year | What it gave us |
|---|---|---|
| Lamport, "Time, Clocks, and the Ordering of Events in a Distributed System" | 1978 | Logical clocks; the idea that "happened before" matters more than wall-clock time |
| Google File System | 2003 | Big files split into replicated chunks, a single master for metadata — the model for HDFS |
| MapReduce | 2004 | Map → shuffle → reduce over huge datasets on commodity machines |
| Bigtable | 2006 | Wide-column storage, SSTables, memtables, Bloom filters — ancestor of HBase and Cassandra's storage |
| Chubby | 2006 | A Paxos-based lock and configuration service — the model for ZooKeeper and etcd |
| Amazon Dynamo | 2007 | Consistent hashing, sloppy quorums, hinted handoff, vector clocks — ancestor of Cassandra and Riak |
| Spanner | 2012 | Globally distributed, strongly consistent transactions using TrueTime (bounded clock uncertainty) |
| Raft, "In Search of an Understandable Consensus Algorithm" | 2014 | A consensus algorithm designed to be easier to understand than Paxos — used by etcd, Consul, CockroachDB, Kafka KRaft |


## Messaging and stream processing

### Why asynchronous messaging

**Synchronous chain (fragile and slow):**

```text
POST /orders → Order service ──► Email service (800 ms) ──► Analytics (200 ms) ──► Loyalty points (300 ms)
               user waits 1.3 s+; if Email is down, placing an order fails
```

**With a message broker:**

```text
POST /orders → Order service: save order, publish "OrderPlaced" → reply 201 in 30 ms
                                        │
                     Broker (Kafka / RabbitMQ / SQS)
                ┌───────────────────────┼────────────────────────┐
           Email worker           Analytics consumer        Loyalty consumer
       (retries if SMTP down)     (batches events)          (catches up later if slow)
```

What you get:
- **Decoupling:** the order service doesn't know or care who listens. Adding a "fraud check" consumer needs no change to it.
- **Fast responses:** slow work happens after the user gets a reply.
- **Spike absorption:** 50,000 orders in a minute queue up; workers drain them at their own pace.
- **Failure isolation + retries:** email outage → messages wait in the queue instead of failing orders.
- **Fan-out:** one event, many independent consumers.

What it costs: eventual consistency (the email arrives seconds later), duplicate messages to handle, another system to run, harder debugging (follow an event through traces).

### Queue vs log

Two different designs hide behind "message broker":

**Message queue (RabbitMQ, SQS) — a to-do list.** Each message is a task taken by **one** worker; once acknowledged, it's deleted.

```text
Producer → [ job1, job2, job3 ] → worker A takes job1, worker B takes job2 (competing consumers)
           job1 acked → deleted forever
```

**Log (Kafka, Kinesis, Pulsar) — an append-only journal.** Messages stay for a retention period (e.g., 7 days). Each consumer group tracks its own **offset** (how far it has read).

```text
Partition 0:  [ e0 | e1 | e2 | e3 | e4 | e5 | … ]   (nothing is deleted on read)
                           ▲              ▲
          analytics group offset=2   email group offset=5     ← independent readers
          Bug in analytics? Fix it, reset its offset to 0, replay history.
```

| | Queue (RabbitMQ, SQS) | Log (Kafka) |
|---|---|---|
| After processing | Message deleted | Message kept until retention expires |
| Replay old messages | No | Yes — move the offset back |
| Many independent consumers | Needs one queue copy per consumer | Built in: each consumer group reads everything |
| Ordering | Best effort (FIFO variants exist) | Strict **within a partition** |
| Per-message features | Routing rules, priorities, delays, per-message ack/visibility timeout | Minimal — patterns needed for delays/priorities |
| Throughput | High | Very high (sequential disk I/O, batching) |
| Typical use | Background jobs, task distribution | Event streams, CDC, analytics pipelines, event sourcing, audit trails |

### Kafka internals

```text
Topic "orders" (3 partitions, replication factor 3)

Partition 0: leader on broker 1, followers on brokers 2, 3   [0][1][2][3][4]…
Partition 1: leader on broker 2, followers on brokers 3, 1   [0][1][2]…
Partition 2: leader on broker 3, followers on brokers 1, 2   [0][1][2][3]…
```

**Producing:**
- A message has an optional **key**. Kafka picks the partition with `hash(key) % partitions` → **all messages with the same key land in the same partition, in order.** Key by `order_id` → every event of order 42 is processed in sequence. No key → spread across partitions (modern clients send a whole batch to one partition, then move to the next), with no ordering guarantee.
- Producers batch and compress messages for throughput.

**Durability settings that matter:**

| Setting | Meaning |
|---|---|
| `replication.factor=3` | Each partition stored on 3 brokers |
| `acks=all` | The leader acknowledges only after all **in-sync replicas (ISR)** have the message |
| `min.insync.replicas=2` | Refuse writes if fewer than 2 replicas are in sync (don't silently become a single copy) |
| `enable.idempotence=true` | Producer retries don't create duplicates (sequence numbers per producer) |

With these, losing one broker loses no acknowledged data.

**Consuming — consumer groups:**

```text
Group "email-service" with 2 consumers reading a 3-partition topic:
  consumer A ← partitions 0, 1
  consumer B ← partition 2
Add consumer C → rebalance → A←0, B←1, C←2
Add consumer D → D sits idle: a partition is read by only ONE consumer in a group
→ max parallelism of a group = number of partitions (choose partitions with growth in mind)
```
A different group (e.g., "analytics") gets its own copy of every message.

**Offsets:** a consumer periodically **commits** "I've processed partition 0 up to offset 1042" (stored in an internal Kafka topic). After a crash or rebalance, the new owner resumes from the last committed offset.

**Why Kafka is fast:** appends to the end of files (sequential I/O), relies on the OS page cache, batches and compresses, and sends data from disk to network without copying it through the application (zero-copy).

**Retention & compaction:** delete data older than N days or beyond a size; or **log compaction** keeps only the **latest** message per key (a changelog of current state: "user 42's latest address").

Runnable model of keyed partitioning and consumer groups:

```python
import zlib
from collections import defaultdict

# toy model; real Kafka hashes keys with murmur2
class MiniKafka:
    def __init__(self, partitions: int):
        self.logs = [[] for _ in range(partitions)]
        # (group, partition) -> next offset to read
        self.committed = defaultdict(int)

    def produce(self, key: str, value):
        p = zlib.crc32(key.encode()) % len(self.logs)
        self.logs[p].append((key, value))
        return p

    def assign(self, consumers: list[str]) -> dict[str, list[int]]:
        assignment = {c: [] for c in consumers}
        for p in range(len(self.logs)):
            assignment[consumers[p % len(consumers)]].append(p)
        return assignment

    def poll(self, group, partition, max_records=100):
        start = self.committed[(group, partition)]
        return start, self.logs[partition][start:start + max_records]

    def commit(self, group, partition, next_offset):
        self.committed[(group, partition)] = next_offset

k = MiniKafka(partitions=3)
for event in ["created", "paid", "shipped"]:
    k.produce("order-42", event)
for i in range(30):
    k.produce(f"order-{i}", "created")

p42 = k.produce("order-42", "delivered")
assert [v for key, v in k.logs[p42] if key == "order-42"] == ["created", "paid", "shipped", "delivered"]

assert k.assign(["a", "b"]) == {"a": [0, 2], "b": [1]}
# more consumers than partitions → idle
assert k.assign(["a", "b", "c", "d"])["d"] == []

start, batch = k.poll("email", p42)
k.commit("email", p42, start + len(batch))
assert k.poll("email", p42)[1] == []                      # email group is caught up
# analytics group reads independently
assert len(k.poll("analytics", p42)[1]) == len(batch)
```

### RabbitMQ and SQS

**RabbitMQ (classic message broker):**

```text
Producer → Exchange ──routing rules──► Queue(s) → Consumers
  direct exchange : route by exact routing key   ("email" → email_queue)
  topic exchange  : wildcard patterns            ("order.*.paid")
  fanout exchange : copy to every bound queue
```
- Consumers **ack** each message; unacked messages are redelivered if the consumer dies.
- **Prefetch** limits how many unacked messages one consumer holds (spreads work fairly).
- Supports priorities, per-message TTL, **dead-letter exchanges**.

**AWS SQS (managed queue):**
- **Visibility timeout:** when a worker receives a message, it becomes invisible to others for N seconds. Delete it when done; if the worker crashes, it reappears and another worker gets it.

```text
worker A receives msg (invisible for 30 s) ── processes ── deletes ✓
worker B receives msg (invisible for 30 s) ── crashes ── 30 s later msg is visible again → worker C retries
```
- Set the timeout longer than the processing time (or extend it while working) — otherwise a slow job is processed twice.
- **Standard queues:** nearly unlimited throughput, at-least-once, best-effort order. **FIFO queues:** ordering per *message group ID*, deduplication window, lower throughput.
- **Redrive policy:** after N failed receives, move the message to a DLQ.

### Delivery semantics and ordering

Where you commit the offset/ack decides what a crash does:

```text
At-most-once:   commit offset → process   crash after commit, before processing → message LOST
At-least-once:  process → commit offset   crash after processing, before commit → processed TWICE
```
**Default to at-least-once + idempotent consumers** ([Exactly-once — the honest answer](#exactly-once--the-honest-answer)): losing data is worse than handling a duplicate, and duplicates are easy to neutralize.

```python
import sqlite3

def run_consumer(messages, crash_before_commit_at=None, idempotent=False, db=None, state=None):
    """Processes from the last committed offset; optionally crashes after processing one message."""
    offset = state["committed"]
    while offset < len(messages):
        msg_id, amount = messages[offset]
        if idempotent:
            try:
                db.execute("INSERT INTO processed VALUES (?)", (msg_id,))   # dedupe key
                state["balance"] += amount
            except sqlite3.IntegrityError:
                # duplicate → skip
                pass
        else:
            state["balance"] += amount
        if offset == crash_before_commit_at:
            crash_before_commit_at = None
            # "crash": offset not committed; restart re-reads this message
            continue
        offset += 1
        state["committed"] = offset

msgs = [("m1", 100), ("m2", 50), ("m3", 25)]

state = {"committed": 0, "balance": 0}
run_consumer(msgs, crash_before_commit_at=1, state=state)
assert state["balance"] == 225                        # m2 applied twice (should be 175)

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE processed (msg_id TEXT PRIMARY KEY)")
state = {"committed": 0, "balance": 0}
run_consumer(msgs, crash_before_commit_at=1, idempotent=True, db=db, state=state)
# duplicate delivery, single effect
assert state["balance"] == 175
```
(In real code the dedupe insert and the business update share one DB transaction.)

**Ordering:**
- Kafka guarantees order **within a partition** only. Key messages by the entity whose order matters (`account_id`, `order_id`): order within an entity, parallelism across entities.
- Retries can reorder (message 1 fails and goes to a retry topic while message 2 succeeds). If strict per-key order matters, block that key until message 1 succeeds, or carry version numbers and let consumers ignore older versions.

### Failure handling patterns

```text
main topic ──► consumer ──✓──► done
                  │ transient error (timeout, 503, rate limit)
                  ▼
           retry-1m topic ──(consumer waits until 1 min passed)──► retry
                  │ fails again
                  ▼
           retry-10m topic ──► retry
                  │ fails again / non-retryable error (bad payload)
                  ▼
           DLQ (dead-letter queue) + alert  ──► human fixes the bug/data ──► replay into main topic
```

- **Retry with exponential backoff + jitter** for transient failures, a few times.
- **Separate retry topics** so a failing message doesn't block the partition behind it (in-place retries stall every later message in that partition).
- **DLQ:** after N attempts, or immediately for non-retryable errors. Store the original message + error + attempt count + timestamps.
- **Poison pill:** a malformed message that crashes the consumer on every attempt → catch exceptions per message, DLQ it, keep going.
- **Replay:** after fixing, re-publish DLQ messages; idempotent consumers make this safe.
- **Monitor consumer lag** (latest offset − committed offset). Growing lag = consumers can't keep up → alert and scale.

### Event-driven patterns

**Event notification** — a thin event; consumers fetch what they need:
```json
{"type": "OrderPlaced", "order_id": 42}
```
Small and decoupled, but consumers call back into the order service (load, coupling at read time).

**Event-carried state transfer** — the event contains the data:
```json
{"type": "OrderPlaced", "order_id": 42, "user_id": 9, "items": [...], "total": 498, "address": {...}}
```
Consumers keep their own local copy, no callbacks; events are bigger and the schema is a contract (version it, e.g., with a schema registry).

**Event sourcing** — store the **events** as the source of truth; current state is computed by replaying them.

```text
Account 42 events:  Opened(0) → Deposited(500) → Withdrew(120) → Deposited(50)
Current balance = replay = 430          (snapshots every N events make replay fast)
```
Perfect audit trail, time travel ("balance on May 1"), easy to build new views from history. Costs: querying current state needs read models; changing event schemas is hard; more complex than CRUD.

**CQRS (command query responsibility segregation)** — separate the write model from read models:

```text
Commands (writes) → validated, normalized write DB ──events/CDC──► read models:
                                                       • search index (Elasticsearch)
                                                       • denormalized "order summary" table
                                                       • cache entries
Queries (reads)   → whichever read model fits the screen
```
Reads and writes scale and evolve independently; read models are eventually consistent.

### Stream processing

Batch processing runs on a finished dataset ("yesterday's orders"). **Stream processing** computes continuously as events arrive ("orders per city in the last minute, updated every minute"). Engines: Flink, Kafka Streams, Spark Structured Streaming.

**Windows** — slicing an infinite stream into finite chunks:

```text
Tumbling (1 min, no overlap):     [12:00–12:01) [12:01–12:02) [12:02–12:03)
Sliding/hopping (5 min every 1):  [12:00–12:05) [12:01–12:06) [12:02–12:07) …
Session (gap 30 min):             a user's clicks grouped until 30 min of inactivity
```

**Event time vs processing time:** a phone in a tunnel sends a click that happened at 12:00:50 but arrives at 12:03:10. Count it in the 12:00 window (event time — correct) or the 12:03 window (processing time — easy but wrong)?

**Watermarks** answer "when can I close the 12:00 window?" A watermark of 12:01:30 means "I believe I've now seen all events up to 12:01:30". Windows ending before the watermark are emitted; events arriving later than an **allowed lateness** go to a side output/correction path.

```python
from collections import defaultdict

def tumbling_counts(events, window=60, allowed_lateness=30):
    """events: (event_time, arrival_time, key) in arrival order. Watermark = max event time seen - lateness."""
    open_windows = defaultdict(lambda: defaultdict(int))
    results, late, watermark = {}, [], float("-inf")
    for event_time, _arrival, key in events:
        start = event_time - event_time % window
        # window already closed → too late
        if start + window <= watermark:
            late.append((event_time, key))
            continue
        open_windows[start][key] += 1
        watermark = max(watermark, event_time - allowed_lateness)
        for s in [s for s in open_windows if s + window <= watermark]:
            results[s] = dict(open_windows.pop(s))           # emit closed windows
    for s, counts in open_windows.items():                   # end of stream: flush
        results[s] = dict(counts)
    return results, late

# 50 arrives late but within lateness
events = [(5, 5, "pune"), (20, 21, "delhi"), (50, 95, "pune"),
          # event at t=10 arrives far too late
          (70, 71, "pune"), (100, 101, "delhi"), (10, 130, "delhi")]
results, late = tumbling_counts(events)
# late-but-allowed event counted in the right window
assert results[0] == {"pune": 2, "delhi": 1}
assert results[60] == {"pune": 1, "delhi": 1}
# beyond allowed lateness → side output
assert late == [(10, "delhi")]
```

**State and fault tolerance:** a stream job keeps state (counts per key per window) locally and **checkpoints** it to durable storage together with input offsets. After a crash it restores the checkpoint and re-reads from those offsets → state stays exactly right.

**Lambda vs Kappa:**
- **Lambda:** a batch layer recomputes accurate results from raw data periodically + a speed layer gives fast approximate results; merge at query time. Two codebases.
- **Kappa:** stream processing only; to recompute, replay the log through a new version of the job. One codebase.
