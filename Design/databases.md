# Databases and storage

SQL, relational internals, NoSQL modeling, replication, partitioning and sharding, and storage types.

## Contents

- [Relational modeling and SQL](#relational-modeling-and-sql)
  - [Tables, keys and relationships](#tables-keys-and-relationships)
  - [Normalization: 1NF, 2NF, 3NF, BCNF](#normalization-1nf-2nf-3nf-bcnf)
  - [SQL you must be able to write](#sql-you-must-be-able-to-write)
  - [Joins: what they return and how the database runs them](#joins-what-they-return-and-how-the-database-runs-them)
  - [Query execution and EXPLAIN](#query-execution-and-explain)
  - [Views, materialized views, stored procedures and triggers](#views-materialized-views-stored-procedures-and-triggers)
  - [DBMS interview questions](#dbms-interview-questions)
  - [A story worth knowing: Uber, Postgres and write amplification](#a-story-worth-knowing-uber-postgres-and-write-amplification)
- [Databases: relational internals](#databases-relational-internals)
  - [ACID](#acid)
  - [How a write is made durable: WAL](#how-a-write-is-made-durable-wal)
  - [MVCC (multi-version concurrency control)](#mvcc-multi-version-concurrency-control)
  - [Isolation levels and anomalies](#isolation-levels-and-anomalies)
  - [Locks inside the database: 2PL, row, gap and next-key locks](#locks-inside-the-database-2pl-row-gap-and-next-key-locks)
  - [Indexes](#indexes)
  - [B-tree vs LSM-tree storage engines](#b-tree-vs-lsm-tree-storage-engines)
  - [Normalization vs denormalization](#normalization-vs-denormalization)
  - [Connection pooling](#connection-pooling)
  - [Lessons from production databases](#lessons-from-production-databases)
- [Databases: NoSQL and data modeling](#databases-nosql-and-data-modeling)
  - [Choosing a database](#choosing-a-database)
  - [Wide-column (Cassandra) modeling](#wide-column-cassandra-modeling)
  - [DynamoDB modeling](#dynamodb-modeling)
  - [Document (MongoDB) modeling](#document-mongodb-modeling)
  - [Graph databases](#graph-databases)
  - [Time-series and columnar](#time-series-and-columnar)
  - [OLTP vs OLAP](#oltp-vs-olap)
- [Replication](#replication)
  - [Why](#why)
  - [Leader-follower (primary-replica)](#leader-follower-primary-replica)
  - [Replication lag problems](#replication-lag-problems)
  - [Failover](#failover)
  - [Multi-leader](#multi-leader)
  - [Leaderless (Dynamo-style)](#leaderless-dynamo-style)
  - [When failover goes wrong: GitHub, October 2018](#when-failover-goes-wrong-github-october-2018)
- [Partitioning and sharding](#partitioning-and-sharding)
  - [Terms](#terms)
  - [When to shard](#when-to-shard)
  - [Strategies](#strategies)
  - [Choosing the shard key (most important sharding decision)](#choosing-the-shard-key-most-important-sharding-decision)
  - [Consistent hashing in detail](#consistent-hashing-in-detail)
  - [Problems after sharding](#problems-after-sharding)
  - [How companies actually sharded](#how-companies-actually-sharded)
- [Storage: block, file, object, data lake, warehouse](#storage-block-file-object-data-lake-warehouse)
  - [When object storage went down: S3, 28 February 2017](#when-object-storage-went-down-s3-28-february-2017)

---

## Relational modeling and SQL

Before the internals (indexes, WAL, MVCC), you need to model data well and write SQL fluently. Interviews test this directly ("write a query for…", "normalize this table", "which index?") and indirectly in every design (the data model step of the framework).

### Tables, keys and relationships

- **Primary key:** uniquely identifies a row; never null; ideally never changes.
- **Candidate keys:** all columns (or column sets) that *could* be the primary key (`user_id`, `email`).
- **Unique key:** enforces uniqueness on a non-primary column (`email`). Most databases (Postgres, MySQL, Oracle, SQLite) allow **many** NULLs in a unique column, because NULL is never equal to NULL; SQL Server allows only one. Postgres 15+ can opt out with `NULLS NOT DISTINCT`.
- **Composite key:** more than one column (`(order_id, line_no)`).
- **Foreign key:** a column that must match a primary key in another table (`orders.user_id → users.id`); the database rejects orphans and can cascade deletes.
- **Surrogate vs natural key:**
  - Natural = a real-world value (email, PAN number). Problem: real-world values change and leak meaning.
  - Surrogate = a meaningless generated ID (auto-increment, UUIDv7, Snowflake). **Default to surrogate keys**, plus a unique constraint on the natural key.

**Relationship types and how to store them:**

```text
1 : 1   user ── user_profile          → profile.user_id PRIMARY KEY REFERENCES users(id)
1 : N   user ──< orders               → orders.user_id REFERENCES users(id)  (FK on the "many" side)
N : M   students >──< courses         → junction table enrollments(student_id, course_id, enrolled_at)
                                         PRIMARY KEY (student_id, course_id)
```

### Normalization: 1NF, 2NF, 3NF, BCNF

*Asked often in campus and DBMS rounds; in system design you mostly need the intuition: one fact in one place.*

Start with one messy table of food orders:

```text
order_id | customer_name | customer_phone | items                    | restaurant_id
    | restaurant_name
9001     | Asha          | 98xxxxx001     | "Dosa x2, Coffee x1"     | 7             | Udupi Café
9002     | Asha          | 98xxxxx001     | "Idli x3"                | 7             | Udupi Café
```

**Problems (anomalies):**
- **Update anomaly:** Asha changes her phone → must update every order row; miss one and data contradicts itself.
- **Insert anomaly:** can't store a new restaurant until someone orders from it.
- **Delete anomaly:** deleting the last order of a restaurant deletes the restaurant's name too.

**1NF — atomic values, no repeating groups.** `items` holds a list → split into rows:
```text
order_items(order_id, item_name, qty)
```

**2NF — 1NF + every non-key column depends on the *whole* key** (matters for composite keys). In `order_items(order_id, item_name, qty, item_price)`, `item_price` depends only on `item_name`, not on the order → move it to `menu_items(item_name, price)`.

**3NF — 2NF + no non-key column depends on another non-key column (no transitive dependency).** In `orders`, `restaurant_name` depends on `restaurant_id`, not on `order_id` → move it to `restaurants(id, name)`. Same for customer details → `customers(id, name, phone)`.

**BCNF — every determinant is a candidate key.** A stricter 3NF that matters in rare overlapping-key cases. Example: `(student, course, instructor)` where each instructor teaches one course: `instructor → course` but `instructor` isn't a key → split into `(student, instructor)` and `(instructor, course)`.

**Result:**
```text
customers(id, name, phone)
restaurants(id, name)
menu_items(id, restaurant_id, name, price)
orders(id, customer_id, restaurant_id, created_at)
order_items(order_id, menu_item_id, qty, unit_price_at_order)   ← price copied deliberately: history
```
That last column is **deliberate denormalization**: an order must keep the price paid, not today's price. Normalize by default; denormalize on purpose, for history or read speed ([Normalization vs denormalization](#normalization-vs-denormalization)).

### SQL you must be able to write

Most "write a query" questions use a handful of patterns. All of these run on SQLite (window functions included):

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE employees (id INTEGER PRIMARY KEY, name TEXT, dept TEXT, salary INTEGER, manager_id INTEGER);
INSERT INTO employees VALUES
  (1, 'Asha',  'eng',   300, NULL),
  (2, 'Ravi',  'eng',   250, 1),
  (3, 'Meera', 'eng',   250, 1),
  (4, 'John',  'sales', 200, 1),
  (5, 'Sara',  'sales', 180, 4),
  (6, 'Ravi',  'ops',   150, 1);
CREATE TABLE orders (id INTEGER PRIMARY KEY, employee_id INTEGER, amount INTEGER, created_at TEXT);
INSERT INTO orders VALUES (1, 4, 100, '2025-05-01'), (2, 4, 50, '2025-05-02'), (3, 5, 70, '2025-05-02');
""")
q = lambda sql: db.execute(sql).fetchall()

# 1. Second highest DISTINCT salary
assert q("SELECT MAX(salary) FROM employees WHERE salary < (SELECT MAX(salary) FROM employees)") == [(250,)]

# 2. Nth highest salary (N = 3) with DENSE_RANK — ties share a rank
assert q("""SELECT DISTINCT salary FROM (
              SELECT salary, DENSE_RANK() OVER (ORDER BY salary DESC) AS r FROM employees)
            WHERE r = 3""") == [(200,)]

# 3. Highest-paid employee(s) in each department
assert q("""SELECT dept, name FROM (
              SELECT dept, name, RANK() OVER (PARTITION BY dept ORDER BY salary DESC) AS r FROM employees)
            WHERE r = 1 ORDER BY dept, name""") == [("eng", "Asha"), ("ops", "Ravi"), ("sales", "John")]

# 4. Departments with more than 2 people and their average salary (WHERE filters rows, HAVING filters groups)
assert q("SELECT dept, COUNT(*), AVG(salary) FROM employees GROUP BY dept HAVING COUNT(*) > 2") == [("eng", 3, 800 / 3)]

# 5. Duplicate names
assert q("SELECT name, COUNT(*) FROM employees GROUP BY name HAVING COUNT(*) > 1") == [("Ravi", 2)]

# 6. Employees with no orders (anti-join: LEFT JOIN … IS NULL, or NOT EXISTS)
assert q("""SELECT e.name FROM employees e LEFT JOIN orders o ON o.employee_id = e.id
            WHERE o.id IS NULL ORDER BY e.id""") == [("Asha",), ("Ravi",), ("Meera",), ("Ravi",)]

# 7. Self join: employee and their manager
assert q("""SELECT e.name, m.name FROM employees e JOIN employees m ON e.manager_id = m.id
            WHERE e.id = 5""") == [("Sara", "John")]

# 8. Running total of order amounts by date (window frame)
assert q("""SELECT created_at, SUM(amount) OVER (ORDER BY created_at, id) FROM orders""") == \
       [("2025-05-01", 100), ("2025-05-02", 150), ("2025-05-02", 220)]

# 9. Each employee's salary vs department average (window without collapsing rows).
#    Gotcha: window functions run AFTER WHERE — filtering first would average over one row.
wrong = q("SELECT salary - AVG(salary) OVER (PARTITION BY dept) FROM employees WHERE id = 2")
assert wrong == [(0.0,)]
row = q("""SELECT name, diff FROM (
             SELECT id, name, salary - AVG(salary) OVER (PARTITION BY dept) AS diff FROM employees)
           WHERE id = 2""")
assert round(row[0][1], 1) == round(250 - 800 / 3, 1)

# 10. Org chart: everyone under Asha (recursive CTE)
assert q("""WITH RECURSIVE reports(id) AS (
              SELECT id FROM employees WHERE manager_id = 1
              UNION ALL
              SELECT e.id FROM employees e JOIN reports r ON e.manager_id = r.id)
            SELECT COUNT(*) FROM reports""") == [(5,)]
```

**Execution order of a SELECT** (explains why you can't use a column alias in WHERE but can in ORDER BY):

```text
FROM / JOIN → WHERE → GROUP BY → HAVING → SELECT (window functions here) → DISTINCT → ORDER BY → LIMIT
```

### Joins: what they return and how the database runs them

**What each join returns** (orders ⋈ customers):

| Join | Returns |
|---|---|
| INNER | Only matching pairs |
| LEFT (OUTER) | All left rows; right columns NULL when no match |
| RIGHT (OUTER) | Mirror of LEFT |
| FULL (OUTER) | All rows from both sides |
| CROSS | Every combination (n × m) — rarely intended |
| SELF | A table joined to itself (employee ↔ manager) |
| SEMI / ANTI (via EXISTS / NOT EXISTS) | Left rows that do / don't have a match, without duplicating them |

**How the database executes a join — the three algorithms:**

| Algorithm | How | Good when | Cost |
|---|---|---|---|
| **Nested loop** | For each row of the outer table, look up matches in the inner (ideally via an index) | Outer side small + index on the inner join column | O(n × log m) with index; O(n × m) without (disaster) |
| **Hash join** | Build a hash table on the smaller input's join key, probe it with each row of the bigger | Large inputs, equality joins, no useful index | O(n + m), needs memory for the hash table |
| **Merge join** | Both inputs sorted on the join key → walk them together | Inputs already sorted (index order) or need sorted output | O(n + m) after sorting |

The **query optimizer** picks one using table statistics (row counts, value distributions). A wrong estimate (stale statistics) → wrong algorithm → a query that was 10 ms becomes 30 s. That's why databases run `ANALYZE` and why "the query suddenly got slow" is often a plan change.

```python
from collections import defaultdict

orders = [(1, 10), (2, 11), (3, 10), (4, 12)]                 # (order_id, customer_id)
customers = [(10, "Asha"), (11, "Ravi")]

def nested_loop(outer, inner):
    # n × m comparisons
    return [(o, c) for o in outer for c in inner if o[1] == c[0]]

def hash_join(probe, build):
    table = defaultdict(list)
    # build on the smaller side
    for c in build:
        table[c[0]].append(c)
    return [(o, c) for o in probe for c in table.get(o[1], [])]           # n + m work

def merge_join(left, right):
    left, right = sorted(left, key=lambda r: r[1]), sorted(right)
    out, j = [], 0
    for o in left:
        while j < len(right) and right[j][0] < o[1]:
            j += 1
        k = j
        while k < len(right) and right[k][0] == o[1]:
            out.append((o, right[k]))
            k += 1
    return out

expected = sorted(nested_loop(orders, customers))
assert sorted(hash_join(orders, customers)) == expected == sorted(merge_join(orders, customers))
# order 4's customer 12 doesn't exist (inner join)
assert len(expected) == 3
```

### Query execution and EXPLAIN

```text
SQL text → parser (syntax) → rewriter/binder (resolve tables, views)
        → optimizer: enumerate plans (index vs scan, join order, join algorithm),
                     estimate the cost of each from table statistics
        → executor: runs the chosen plan, row by row or in batches
```

**Reading a plan** (`EXPLAIN ANALYZE` in Postgres, `EXPLAIN` in MySQL/SQLite): look for
- **Seq Scan / SCAN** on a big table where you expected an index → missing or unusable index.
- **Estimated vs actual rows** far apart → stale statistics.
- **Sort** or **temp B-tree** on a large result → an index could provide the order.
- **Nested loop** over two big inputs → missing index on the join column.

**Classic reasons a query is slow:**
1. Function on an indexed column (`WHERE DATE(created_at) = …`, `LOWER(email) = …`) → rewrite as a range or use an expression index.
2. Leading wildcard `LIKE '%abc'` → full scan; use full-text search.
3. `OR` across different columns → may skip indexes; consider `UNION`.
4. Implicit type conversion (comparing a string column to a number).
5. `SELECT *` pulling large columns you don't need (prevents covering indexes).
6. N+1 queries from the application (see [GraphQL](api-design.md#graphql)).
7. `OFFSET 100000` pagination → keyset pagination ([Pagination](api-design.md#pagination)).

### Views, materialized views, stored procedures and triggers

*Asked occasionally; one paragraph each.*

- **View:** a saved query you can select from like a table. No data stored; it runs every time. Used to simplify and to restrict columns per role.
- **Materialized view:** the query's **result is stored** and refreshed on demand or on a schedule. Great for expensive aggregations (daily revenue per city) at the cost of staleness. Postgres: `REFRESH MATERIALIZED VIEW CONCURRENTLY`.
- **Stored procedure:** code that runs inside the database. Fewer round trips, but business logic in the DB is harder to test, version and scale — most modern teams keep it in the application.
- **Trigger:** code the DB runs automatically on insert/update/delete (audit logs, updated_at timestamps). Hidden side effects make debugging hard; use sparingly. For "react to changes" at scale, prefer CDC ([Distributed transactions](distributed-systems.md#distributed-transactions)).

### DBMS interview questions

| Question | Short answer |
|---|---|
| DELETE vs TRUNCATE vs DROP | DELETE removes chosen rows, logged per row, can roll back, fires triggers. TRUNCATE removes all rows fast (deallocates pages), minimal logging. DROP removes the table itself |
| WHERE vs HAVING | WHERE filters rows before grouping; HAVING filters groups after GROUP BY |
| UNION vs UNION ALL | UNION removes duplicates (extra sort/hash); UNION ALL keeps them and is faster |
| Primary key vs unique key | PK: one per table, never NULL, often the clustered index. Unique: many per table; most databases allow multiple NULLs (SQL Server allows one) |
| Clustered vs non-clustered index | Clustered: the table rows are stored in index order (one per table, InnoDB's PK). Non-clustered: separate structure pointing to rows |
| CHAR vs VARCHAR | Fixed vs variable length; use VARCHAR/TEXT unless values are truly fixed-width |
| NULL behaviour | `NULL = NULL` is unknown (not true) → use `IS NULL`; `COUNT(col)` skips NULLs, `COUNT(*)` doesn't |
| What is a deadlock in a DB? | Two transactions each hold a row lock the other needs; the DB detects the cycle and aborts one → app must retry. Avoid by locking rows in a consistent order |
| OLTP vs OLAP | See [OLTP vs OLAP](#oltp-vs-olap) |
| When to denormalize | Read-heavy paths that would otherwise need expensive joins; history that must not change (prices at purchase time) |

### A story worth knowing: Uber, Postgres and write amplification

In 2016 Uber published "Why Uber Engineering Switched from Postgres to MySQL". Their tables were update-heavy and carried many indexes. In Postgres an update writes a new version of the row, and every index that points at the row's physical location has to be updated too — so one logical change turned into many disk writes (**write amplification**). Their replication shipped those physical changes between data centers, multiplying bandwidth.

The interesting part for interviews isn't "MySQL beat Postgres" — plenty of large companies run Postgres happily, and Postgres has features (like HOT updates) that avoid some of this cost. It's that **the shape of your writes** (how often rows change, how many indexes they touch) should drive the choice of engine and schema. When you add an index in a design discussion, say what it costs on writes.


## Databases: relational internals

### ACID

A **transaction** groups several statements into one unit. ACID describes what the database promises about it. Example: transfer ₹100 from account A to B:

```sql
BEGIN;
UPDATE accounts SET balance = balance - 100 WHERE id = 'A';
UPDATE accounts SET balance = balance + 100 WHERE id = 'B';
COMMIT;
```

- **Atomicity:** both updates happen, or neither. If the server crashes after the first `UPDATE`, recovery undoes it — money never disappears.
- **Consistency:** constraints hold before and after (`CHECK (balance >= 0)`, foreign keys, unique keys). A transaction that would break one is rejected.
- **Isolation:** another transaction never sees the half-done state (A debited, B not yet credited). How strictly this is enforced is the **isolation level** ([Isolation levels and anomalies](#isolation-levels-and-anomalies)).
- **Durability:** once `COMMIT` returns, the change survives a power cut — because it's in the WAL on disk ([How a write is made durable: WAL](#how-a-write-is-made-durable-wal)).

### How a write is made durable: WAL

Writing data pages in place on every commit would mean many random disk writes (slow). Instead databases use a **write-ahead log (WAL)**:

```text
COMMIT of "UPDATE accounts … id='A'":
1. Append a log record "page 17, account A: 500 → 400" to the WAL  (sequential, fast)
2. fsync the WAL   ← the durability point; COMMIT returns now
3. Change page 17 in memory (buffer pool); mark it dirty
4. Later, a checkpoint writes dirty pages to the data files in bulk

Crash after step 2 but before step 4?
→ On restart, replay the WAL from the last checkpoint → page 17 is rebuilt → nothing lost.
```

- Sequential appends are much faster than random page writes, and many commits can share one fsync (**group commit**).
- The same WAL stream feeds **replication** (replicas replay it) and **CDC** (Debezium reads it to publish change events).

Toy version of crash recovery:

```python
class ToyDB:
    def __init__(self):
        self.wal: list[tuple] = []       # durable (survives crash)
        self.pages: dict = {}            # data files on disk (updated lazily)
        self.memory: dict = {}           # buffer pool (lost on crash)

    def commit(self, txn_id, changes: dict):
        for key, value in changes.items():
            self.wal.append((txn_id, key, value))
        self.wal.append((txn_id, "COMMIT", None))    # durability point
        self.memory.update(changes)                  # pages flushed later

    def checkpoint(self):
        self.pages.update(self.memory)

    def crash_and_recover(self):
        # RAM is gone; start from disk pages
        self.memory = dict(self.pages)
        committed = {t for t, k, _ in self.wal if k == "COMMIT"}
        for txn_id, key, value in self.wal:          # redo committed changes
            if txn_id in committed and key != "COMMIT":
                self.memory[key] = value

db = ToyDB()
db.commit(1, {"A": 500, "B": 0})
db.checkpoint()
db.commit(2, {"A": 400, "B": 100})                   # committed, not yet checkpointed
db.wal.append((3, "A", 0))                           # txn 3 crashed before COMMIT
db.crash_and_recover()
assert db.memory == {"A": 400, "B": 100}             # txn 2 recovered, txn 3 ignored
```

### MVCC (multi-version concurrency control)

Problem: a long report reads 1M rows while other transactions update them. With plain locks, either the report blocks writers for minutes, or writers block the report.

MVCC's answer: **keep several versions of each row**, and give each transaction a **snapshot** — it sees the database as of the moment it started.

```text
Row "account A" versions:   [balance=500, created by txn 10]  [balance=400, created by txn 25]

Txn 20 (started before txn 25 committed) reads A → sees 500   (its snapshot)
Txn 30 (started after)                    reads A → sees 400
Txn 25 wrote A without waiting for readers; readers never waited for txn 25.
```

- **Readers don't block writers, writers don't block readers.** Two writers on the **same row** still conflict — the second waits (or fails, at stricter isolation levels).
- **Postgres:** old row versions stay in the table until **VACUUM** removes them. If vacuum falls behind (e.g., a transaction left open for hours), tables bloat and queries slow down.
- **MySQL InnoDB:** keeps the latest version in the table and reconstructs older ones from the **undo log**.

### Isolation levels and anomalies

Isolation levels trade correctness for concurrency. To choose one, know what can go wrong:

| Anomaly | What happens (example) |
|---|---|
| **Dirty read** | T1 sees T2's **uncommitted** change; T2 rolls back → T1 acted on data that never existed |
| **Non-repeatable read** | T1 reads balance = 500; T2 commits 400; T1 reads again → 400 within the same transaction |
| **Phantom read** | T1: `COUNT(*) WHERE status='PENDING'` = 5; T2 inserts a pending row; T1 counts again = 6 |
| **Lost update** | T1 and T2 both read stock = 10, both write 10 − 1 = 9 → one sale lost (should be 8) |
| **Write skew** | Rule: ≥ 1 doctor on call. Alice and Bob are on call. Both check "is someone else on call?" → yes → both go off call → nobody on call. Each wrote a *different* row, so no row conflict was detected |

| Level | Prevents | Still allows | Used by |
|---|---|---|---|
| Read uncommitted | — | Everything | Rarely |
| **Read committed** | Dirty reads | Non-repeatable, phantoms, lost updates (read-then-write), write skew | Postgres/Oracle default |
| Repeatable read / snapshot | + non-repeatable (Postgres: + phantoms) | Write skew; (MySQL: some lost-update cases) | MySQL InnoDB default |
| **Serializable** | Everything — as if transactions ran one at a time | — | Postgres SSI aborts conflicting txns → **app must retry** |

**Lost update, the most common interview follow-up — four fixes:**

```sql
-- 1. Atomic update (best when possible): the DB does read+write in one step
UPDATE products SET stock = stock - 1 WHERE id = 9 AND stock > 0;      -- check rows affected

-- 2. Pessimistic lock: lock the row while deciding
BEGIN;
SELECT stock FROM products WHERE id = 9 FOR UPDATE;   -- others wait here
-- application checks the value it read (e.g., stock > 0), then:
UPDATE products SET stock = stock - 1 WHERE id = 9;
COMMIT;

-- 3. Optimistic lock: version column, retry on conflict
-- 0 rows → someone else won
UPDATE products SET stock = 9, version = version + 1 WHERE id = 9 AND version = 4;

-- 4. SERIALIZABLE isolation + retry the transaction on serialization failure
```

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE products (id INTEGER PRIMARY KEY, stock INTEGER, version INTEGER)")
db.execute("INSERT INTO products VALUES (9, 10, 0)")

# Lost update: two "requests" both read stock = 10, then both write 10 - 1.
s1 = db.execute("SELECT stock FROM products WHERE id = 9").fetchone()[0]
s2 = db.execute("SELECT stock FROM products WHERE id = 9").fetchone()[0]
db.execute("UPDATE products SET stock = ? WHERE id = 9", (s1 - 1,))
db.execute("UPDATE products SET stock = ? WHERE id = 9", (s2 - 1,))
# should be 8
assert db.execute("SELECT stock FROM products WHERE id = 9").fetchone()[0] == 9

# Fix 1: atomic conditional update
db.execute("UPDATE products SET stock = 10 WHERE id = 9")
for _ in range(2):
    db.execute("UPDATE products SET stock = stock - 1 WHERE id = 9 AND stock > 0")
assert db.execute("SELECT stock FROM products WHERE id = 9").fetchone()[0] == 8

# Fix 3: optimistic locking — the second writer's stale version updates 0 rows
_, v = db.execute("SELECT stock, version FROM products WHERE id = 9").fetchone()
first = db.execute("UPDATE products SET stock = 7, version = version + 1 WHERE id = 9 AND version = ?", (v,)).rowcount
second = db.execute("UPDATE products SET stock = 7, version = version + 1 WHERE id = 9 AND version = ?", (v,)).rowcount
assert (first, second) == (1, 0)                     # second must re-read and retry
```

**Job queue in SQL** — many workers taking different rows without blocking each other:

```sql
SELECT id FROM jobs WHERE status = 'PENDING' ORDER BY id LIMIT 10 FOR UPDATE SKIP LOCKED;
```
`SKIP LOCKED` skips rows another worker already locked instead of waiting for them.

### Locks inside the database: 2PL, row, gap and next-key locks

*Common in DBMS rounds; useful in design rounds when you explain why a query blocked.*

MVCC lets readers avoid locks, but **writers still lock**. How a database decides what to lock explains most "why did this query wait?" questions.

**Two-phase locking (2PL):** a transaction acquires locks as it goes (growing phase) and releases them only at the end (shrinking phase — in practice at commit, called *strict* 2PL). It guarantees serializability, at the cost of blocking and deadlocks. Classic databases used it for everything; modern ones combine MVCC for reads with locks for writes.

**Lock granularity:**

| Lock | Protects | Example |
|---|---|---|
| Table lock | Whole table | `ALTER TABLE`, `LOCK TABLE`, some bulk operations |
| Row lock | One row | `UPDATE … WHERE id = 9`, `SELECT … FOR UPDATE` |
| Gap lock (MySQL InnoDB) | The *gap* between index entries, so nobody can insert there | Range query under REPEATABLE READ |
| Next-key lock (InnoDB) | A row **plus** the gap before it | Default locking for range scans in InnoDB |
| Intention locks | A marker on the table saying "someone holds row locks inside" | Lets a table-lock request see conflicts without checking every row |

**Why InnoDB uses gap locks:** under REPEATABLE READ, `SELECT … WHERE price BETWEEN 100 AND 200 FOR UPDATE` must stop another transaction from **inserting** a new row with price 150 — otherwise a second read would see a phantom. Locking the gaps in the index range prevents that insert. Side effect: inserts into "nearby" ranges can block unexpectedly, and deadlocks between inserts get more likely. Postgres avoids gap locks and handles phantoms through snapshots plus serializable-snapshot checks instead.

**Shared vs exclusive:** shared (S) locks allow other readers but not writers (`SELECT … FOR SHARE`); exclusive (X) locks block everyone (`FOR UPDATE`, writes).

**Deadlocks in the database:** transaction A locks row 1 then wants row 2; B locks row 2 then wants row 1. The database detects the cycle and aborts one with an error — your code must **retry** that transaction. Prevention: lock rows in a consistent order (e.g., sort IDs), keep transactions short, and index the columns you filter on (an unindexed `UPDATE … WHERE` may lock far more rows than you think).

### Indexes

Without an index, `SELECT * FROM orders WHERE user_id = 42` reads every row (**full table scan**) — fine for 1,000 rows, terrible for 100 million.

**B+ tree index** (the default): a sorted, balanced tree. Each node holds hundreds of keys, so even a billion rows need only ~3–4 levels:

```text
                        [ 1000 | 5000 | 9000 ]                      ← root (in memory)
              ┌───────────┼──────────┼──────────┐
       [100|400|700]  [2000|3000]  [6000|7500]  [9500|…]           ← internal nodes
          │ … │                                                     
   [leaf: 400 → row ptr, 401 → row ptr, …] ⇄ [leaf: 700 …] ⇄ …       ← leaves linked for range scans
```
Lookup `user_id = 401`: root → internal → leaf → row = 3–4 page reads instead of scanning millions. **Range queries** (`created_at BETWEEN …`) find the start leaf and walk the linked leaves.

**Composite indexes and the leftmost-prefix rule.** An index on `(user_id, status, created_at)` is sorted by user_id, then status, then created_at — like a phone book sorted by last name, then first name:

| Query | Uses the index? |
|---|---|
| `WHERE user_id = 42` | Yes (leftmost column) |
| `WHERE user_id = 42 AND status = 'PAID'` | Yes |
| `WHERE user_id = 42 AND status = 'PAID' ORDER BY created_at DESC LIMIT 20` | Yes — fully: no sort needed |
| `WHERE status = 'PAID'` | **No** (skips the first column — like finding everyone named "Asha" in a phone book sorted by last name) |
| `WHERE user_id = 42 AND created_at > …` | Partly (user_id only, then filters) |

Rule of thumb: **equality columns first, then the range/sort column.**

**Other index types and tricks**
- **Covering index:** contains every column the query needs → answered from the index alone (no table lookup).
- **Partial index:** `CREATE INDEX … WHERE status = 'PENDING'` → tiny index for a hot subset.
- **Hash index:** equality only, no ranges.
- **GIN/GiST** (Postgres): full-text search, JSONB, arrays, geospatial.
- **Clustered (InnoDB):** rows are stored inside the primary-key B+ tree; secondary indexes store the primary key. Random UUIDv4 primary keys insert all over the tree (page splits) → prefer time-ordered keys (auto-increment, UUIDv7, Snowflake).

**Costs:** every index must be updated on every insert/update (slower writes, more disk). Indexes on low-selectivity columns (a boolean) rarely help. Functions on a column (`WHERE LOWER(email) = …`) can't use a plain index on `email` → use an expression index.

Watch the query plan change from a full scan to an index search:

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INT, status TEXT, created_at INT)")
db.executemany("INSERT INTO orders (user_id, status, created_at) VALUES (?, ?, ?)",
               [(i % 1000, "PAID" if i % 3 else "PENDING", i) for i in range(20_000)])

def plan(sql):
    return " ".join(row[-1] for row in db.execute("EXPLAIN QUERY PLAN " + sql))

q = "SELECT id FROM orders WHERE user_id = 42 AND status = 'PAID' ORDER BY created_at DESC LIMIT 20"
# no index: read every row
assert "SCAN" in plan(q)
db.execute("CREATE INDEX idx_user_status_time ON orders (user_id, status, created_at)")
assert "SEARCH" in plan(q) and "idx_user_status_time" in plan(q)          # index seek
# no separate sort step
assert "TEMP B-TREE" not in plan(q)
# leftmost column missing → scan
assert plan("SELECT id FROM orders WHERE status = 'PAID'").startswith("SCAN")
```

### B-tree vs LSM-tree storage engines

Two families of storage engines optimize for different workloads.

**B-tree engines (Postgres, MySQL InnoDB):** data lives in pages of a B-tree; an update modifies the page in place (after writing the WAL). Reads are one tree walk. Great for read-heavy and mixed workloads with transactions.

**LSM-tree engines (Cassandra, RocksDB, ScyllaDB, HBase, LevelDB):** never modify in place; turn all writes into sequential appends.

```text
WRITE "user:9 = Pune"
  1. append to commit log (durability)
  2. insert into the memtable (sorted, in memory)
  3. memtable full → flush as an immutable sorted file: SSTable-7

READ "user:9"
  memtable → SSTable-7 (newest) → SSTable-6 → … stop at the first match
  (a Bloom filter per SSTable says "definitely not here" → skip most files without disk reads)

COMPACTION (background)
  merge SSTables, keep only the newest value per key, drop deleted keys (tombstones)
```

| | B-tree | LSM-tree |
|---|---|---|
| Writes | Random page writes | Sequential appends → **very high write throughput** |
| Reads | One tree lookup → fast, predictable | May check several files (Bloom filters help) |
| Deletes | In place | Tombstone markers until compaction (deleted data still costs reads) |
| Background work | Vacuum/checkpoints | Compaction (uses I/O, can cause latency spikes) |
| Best for | OLTP with reads + transactions | Write-heavy: events, messages, time series, logs |

Toy LSM to see the mechanics:

```python
import bisect

class ToyLSM:
    TOMBSTONE = object()

    def __init__(self, memtable_limit=3):
        self.memtable: dict = {}
        # newest first; each is sorted (key, value)
        self.sstables: list[list[tuple]] = []
        self.limit = memtable_limit
        self.files_read = 0

    def put(self, key, value):
        self.memtable[key] = value
        if len(self.memtable) >= self.limit:
            self.sstables.insert(0, sorted(self.memtable.items()))   # flush
            self.memtable = {}

    def delete(self, key):
        self.put(key, self.TOMBSTONE)

    def get(self, key):
        if key in self.memtable:
            v = self.memtable[key]
            return None if v is self.TOMBSTONE else v
        for table in self.sstables:                     # newest to oldest
            self.files_read += 1
            keys = [k for k, _ in table]
            i = bisect.bisect_left(keys, key)
            if i < len(keys) and keys[i] == key:
                v = table[i][1]
                return None if v is self.TOMBSTONE else v
        return None

    def compact(self):
        merged = {}
        for table in reversed(self.sstables):           # oldest first, newer overwrite
            merged.update(table)
        self.sstables = [sorted((k, v) for k, v in merged.items() if v is not self.TOMBSTONE)]

lsm = ToyLSM()
for k, v in [("a", 1), ("b", 2), ("c", 3), ("a", 10), ("d", 4), ("e", 5)]:
    lsm.put(k, v)
lsm.delete("b")
assert lsm.get("a") == 10 and lsm.get("b") is None and len(lsm.sstables) == 2
# third flush (includes b's tombstone)
lsm.put("f", 6); lsm.put("g", 7)
lsm.compact()
assert len(lsm.sstables) == 1 and lsm.get("b") is None and lsm.get("c") == 3
# tombstoned b dropped
assert [k for k, _ in lsm.sstables[0]] == ["a", "c", "d", "e", "f", "g"]
```

### Normalization vs denormalization

**Normalized** (each fact stored once):

```text
orders(id, user_id, restaurant_id, total)      restaurants(id, name, city)
→ "show order with restaurant name" = JOIN; renaming a restaurant = update 1 row
```

**Denormalized** (copy data where it's read):

```text
orders(id, user_id, restaurant_id, restaurant_name, total)
→ no JOIN on read; renaming a restaurant = update it in every order (or accept old names on old orders)
```

| | Normalized | Denormalized |
|---|---|---|
| Reads | Joins (slower at scale, impossible across shards) | One lookup |
| Writes | One place | Fan-out to every copy |
| Consistency | Automatic | Copies can drift until updated |

**Typical production answer:** keep a normalized **source of truth** for writes, and build **denormalized read models** (cache entries, search documents, materialized views, per-query Cassandra tables) updated by events/CDC. This split of write model and read model is called **CQRS**.

Sometimes the copy is *correct* to freeze: an order should keep the **price and name at purchase time**, not today's.

### Connection pooling

Opening a database connection is expensive: TCP handshake + TLS + authentication, and in Postgres a whole **process** per connection (~5–10 MB of memory). So applications keep a **pool** of open connections and reuse them:

```text
request → borrow connection from pool (instant) → run queries → return it to the pool
pool empty? → wait up to N ms → still none → fail fast (timeout) instead of piling up
```

**Sizing — the classic mistake is "more is better":**
- The database has limited CPU cores and disk; beyond a point, more concurrent queries just contend and get slower.
- Total connections = **app instances × pool size per instance**. 50 pods × 20 = 1,000 connections → Postgres struggles.
- Use **Little's law**: needed connections ≈ queries per second × average query time. 2,000 q/s × 5 ms = 10 busy connections on average → a pool of ~20–30 total is plenty.
- **PgBouncer** (transaction pooling) sits between apps and Postgres: thousands of client connections share a few dozen real ones. It doesn't make the database faster — it stops connection overhead from killing it.

### Lessons from production databases

- **Postgres VACUUM and transaction-ID wraparound:** MVCC keeps old row versions until VACUUM cleans them. Several companies (Sentry and Mailchimp's Mandrill among the public write-ups) have had serious outages when vacuum fell behind and Postgres approached transaction-ID wraparound, forcing the database into a protective read-only mode until a long vacuum finished. Lesson: monitor vacuum progress and table bloat; avoid very long-running transactions.

- **InnoDB's clustered index** is why MySQL users are told to prefer sequential primary keys: random UUIDv4 keys insert all over the B+ tree, causing page splits and poor cache locality. This is one reason time-ordered IDs (Snowflake, ULID, UUIDv7 — standardized in RFC 9562 in 2024) became popular.
- **LSM-trees at scale:** Google's Bigtable paper (2006) popularized memtables + SSTables + Bloom filters; that design lives on in HBase, Cassandra, LevelDB and RocksDB (built at Facebook from LevelDB and now embedded in many databases).


## Databases: NoSQL and data modeling

### Choosing a database

Pick by **access pattern** (how data is written and read), **consistency needs**, and **scale** — not by brand.

| Need | Pick | Why |
|---|---|---|
| Transactions across rows/tables, joins, constraints: money, orders, inventory, bookings | **PostgreSQL / MySQL** | ACID, flexible queries, mature tooling |
| Each entity read and written as a whole document; schema changes often | **MongoDB, DynamoDB, Firestore** | One read gets everything; flexible fields |
| Huge write volume, time-ordered data, queries known up front: messages, events, IoT | **Cassandra, ScyllaDB, DynamoDB** | LSM writes, add nodes for linear scale |
| Microsecond lookups, counters, sessions, queues, leaderboards | **Redis** | In memory, rich data structures |
| Full-text search with relevance, filters, facets | **Elasticsearch / OpenSearch** | Inverted index |
| Multi-hop relationship queries: friends-of-friends, fraud rings, knowledge graphs | **Neo4j, Neptune** | Traversals follow pointers |
| Metrics over time | **Prometheus, InfluxDB, TimescaleDB** | Compression, time functions, downsampling |
| Analytics over billions of rows | **ClickHouse, BigQuery, Snowflake, Redshift** | Columnar storage |
| Similarity search on embeddings | **pgvector, Elasticsearch kNN, Pinecone, Milvus** | Approximate nearest-neighbour indexes |
| Files, images, video, backups | **S3 / GCS / R2** | Cheap, durable blob storage |

**Interview line:** "I'll start with Postgres as the source of truth. If one part outgrows it — e.g., chat messages at 200K writes/s — I'll move that part to Cassandra, because the access pattern is 'append and read recent by conversation'."

Many real systems use several: Postgres for orders, Redis for sessions and caching, Elasticsearch for search, S3 for images, Kafka to move changes between them (**polyglot persistence**).

### Wide-column (Cassandra) modeling

**How Cassandra stores data:**
- Each row has a **partition key** → hashed → decides which nodes store it. All rows with the same partition key live together on the same nodes.
- Inside a partition, rows are sorted by **clustering columns**.
- So the fast query is always: "give me rows of **one partition**, in clustering order, maybe a range of it."

**Model by query, not by entity.** In SQL you design tables around entities and join at read time. In Cassandra you design **one table per query** and duplicate data across tables.

Example — a chat app needs two queries:
1. "Latest 50 messages in conversation X" (scroll up for older).
2. "My conversations, most recently active first."

```sql
-- Query 1
CREATE TABLE messages_by_conversation (
  conversation_id uuid,
  month           int,          -- bucket: keeps one partition from growing forever
  message_id      timeuuid,     -- time-ordered unique id
  sender_id       uuid,
  body            text,
  PRIMARY KEY ((conversation_id, month), message_id)
) WITH CLUSTERING ORDER BY (message_id DESC);

SELECT * FROM messages_by_conversation
-- one partition, already sorted
WHERE conversation_id = ? AND month = 202505 LIMIT 50;

-- Query 2: a second table holding a copy of what that screen needs
CREATE TABLE conversations_by_user (
  user_id         uuid,
  last_activity   timestamp,
  conversation_id uuid,
  last_message    text,
  PRIMARY KEY ((user_id), last_activity, conversation_id)
) WITH CLUSTERING ORDER BY (last_activity DESC, conversation_id ASC);
```
Every new message writes to **both** tables. Writes are cheap in Cassandra; reads that touch many partitions are what's expensive.

**Rules and gotchas:**
- No joins, no ad-hoc `WHERE` on non-key columns (secondary indexes exist but are limited) → know your queries first.
- Keep partitions bounded (rule of thumb < ~100 MB / ~100K rows) → time buckets like `month`.
- **Hot partitions:** a partition key with huge traffic (a celebrity's feed) overloads its nodes → add a bucket/salt to spread it.
- **Tunable consistency per query:** `ONE` (fast), `QUORUM` (majority of replicas), `ALL`. `QUORUM` writes + `QUORUM` reads → reads see the latest write ([Quorums](distributed-systems.md#quorums)).
- Updates of the same row resolve by **last-write-wins** using timestamps.

### DynamoDB modeling

- Each item has a **partition key (PK)** and optionally a **sort key (SK)**. Items with the same PK form a collection sorted by SK.
- Queries: get one item by PK+SK, or **query a PK** with conditions on SK (`begins_with`, `between`).
- **Single-table design:** store several entity types in one table with structured keys so one query returns related data:

```text
PK              SK                          attributes
USER#42         PROFILE                     name=Asha, city=Pune
USER#42         ORDER#2025-05-01#9001       total=498, status=DELIVERED
USER#42         ORDER#2025-05-03#9007       total=120, status=PLACED
REST#7          PROFILE                     name=Udupi Café
REST#7          MENU#301                    name=Masala Dosa, price=120

"User 42's profile + orders"   → Query PK = USER#42
"User 42's orders in May"      → Query PK = USER#42 AND SK BETWEEN "ORDER#2025-05" AND "ORDER#2025-05~"
"Restaurant 7's menu"          → Query PK = REST#7 AND SK begins_with "MENU#"
```

- **GSI (global secondary index):** a second PK/SK on the same data for another access pattern (e.g., "orders by status" → GSI with PK = status). Eventually consistent, extra write cost.
- **Capacity:** throughput is split across partitions → a low-cardinality or skewed PK (e.g., PK = today's date) creates a **hot partition** that gets throttled.
- Transactions exist (`TransactWriteItems`, up to 100 items) but are slower; design so most writes touch one item.

Runnable sketch of how "query a partition by sort-key prefix" works (sorted keys + binary search):

```python
import bisect
from collections import defaultdict

class SingleTable:
    def __init__(self):
        self.partitions = defaultdict(list)          # PK -> sorted list of (SK, item)

    def put(self, pk, sk, item):
        rows = self.partitions[pk]
        i = bisect.bisect_left(rows, (sk,))
        if i < len(rows) and rows[i][0] == sk:
            rows[i] = (sk, item)
        else:
            rows.insert(i, (sk, item))

    def query(self, pk, sk_prefix="", reverse=False, limit=None):
        rows = self.partitions.get(pk, [])
        lo = bisect.bisect_left(rows, (sk_prefix,))
        hi = bisect.bisect_left(rows, (sk_prefix + "￿",))     # "￿": highest code point
        out = rows[lo:hi][::-1] if reverse else rows[lo:hi]
        return [sk for sk, _ in out[:limit]]

t = SingleTable()
t.put("USER#42", "PROFILE", {"name": "Asha"})
t.put("USER#42", "ORDER#2025-05-03#9007", {"total": 120})
t.put("USER#42", "ORDER#2025-04-28#8800", {"total": 300})
t.put("USER#42", "ORDER#2025-05-01#9001", {"total": 498})
assert t.query("USER#42", "ORDER#2025-05") == ["ORDER#2025-05-01#9001", "ORDER#2025-05-03#9007"]
# latest order
assert t.query("USER#42", "ORDER#", reverse=True, limit=1) == ["ORDER#2025-05-03#9007"]
# whole collection
assert len(t.query("USER#42")) == 4
```

### Document (MongoDB) modeling

A document holds a whole entity as nested JSON. The key decision is **embed vs reference**:

```js
// EMBED: order lines live inside the order — always read together, bounded size
{ _id: 9001, user_id: 42, status: "DELIVERED",
  items: [ {menu_item_id: 301, name: "Masala Dosa", qty: 2, price: 120} ],
  delivery: { address: "…", rider_id: 77 } }

// REFERENCE: comments are unbounded and shared → separate collection, point by id
{ _id: "c1", post_id: 500, user_id: 42, text: "Nice!" }
```

| Embed when | Reference when |
|---|---|
| Data is read together with the parent | Data is read on its own too |
| Child count is small and bounded | Child count is unbounded (comments, events) |
| Child belongs to one parent | Shared by many (a user referenced by many orders) |

- A single-document update is atomic → design so one business operation touches one document. Multi-document transactions exist but cost more.
- 16 MB document limit → unbounded arrays inside a document are a classic bug.
- Index the fields you filter and sort by; compound index rules are the same leftmost-prefix rules as SQL ([Indexes](#indexes)).

### Graph databases

In a graph database, **relationships are stored as first-class records**. Each node keeps a pointer to its first relationship, and relationships link to each other — so "who are X's friends" is following pointers, not searching an index.

Query "friends of my friends that I don't know yet" in a relational DB = self-joins on a 1-billion-row `friendships` table, once per hop. In a graph DB it's a traversal:

```cypher
MATCH (me:Person {id: 42})-[:FRIENDS_WITH]->(f)-[:FRIENDS_WITH]->(fof)
WHERE NOT (me)-[:FRIENDS_WITH]->(fof) AND fof <> me
RETURN fof.name, count(*) AS mutual ORDER BY mutual DESC LIMIT 10
```
The cost depends on how many edges you walk, **not** on the total size of the graph.

- **Use for:** recommendations ("people you may know"), fraud rings (accounts sharing devices/cards), knowledge graphs, network/dependency analysis, access-control graphs.
- **Native graph storage (Neo4j):** fixed-size node and relationship records linked by pointers, so traversing a node's edges needs no index lookup ("index-free adjacency").
- **Watch out for supernodes:** a node with millions of edges (a celebrity, a "country = India" node) makes traversals through it explode → cap fan-out, filter by edge type, or model it differently.
- Many teams store the core data in Postgres and only the relationship-heavy part in a graph DB.

What "index-free adjacency" looks like on disk:

```text
Node records (fixed size)          Relationship records (fixed size)
┌────────────┬──────────┐          ┌────┬──────┬──────┬───────────┬───────────┐
│ #42 Asha   │ first: r7│ ───────► │ r7 │ from │ to   │ next(42): │ next(57): │
└────────────┴──────────┘          │    │ #42  │ #57  │ r9        │ r3        │
                                   └────┴──────┴──────┴───────────┴───────────┘
"Asha's friends" = start at r7, follow next(42) → r9 → … until null.
Record N lives at offset N × record_size, so each hop is one direct read.
```

### Time-series and columnar

**Time-series databases** store `(series, timestamp, value)`, e.g. `cpu{host="web-3", region="ap-south"} @ 12:00:05 = 71.2`.
- Writes are append-only and arrive in time order; queries are "aggregate this series over a time range".
- **Compression:** consecutive timestamps are nearly evenly spaced and values change slowly → delta-of-delta and XOR encoding get ~1–2 bytes per point instead of 16.
- **Downsampling + retention:** keep raw per-second data for 15 days, per-minute averages for 90 days, hourly for years.
- **Cardinality** (number of unique series) is the scaling limit — see the worked example in [Problem: Metrics, logging, and monitoring system](hld-problems.md#problem-metrics-logging-and-monitoring-system).

**Columnar storage (OLAP):** store each column separately instead of each row together.

```text
Row store (Postgres):      [id=1, user=42, city=Pune, amount=120, …30 more columns]   [id=2, …]
Column store (ClickHouse): id: [1, 2, 3, …]   city: [Pune, Pune, Delhi, …]   amount: [120, 300, 80, …]

"SUM(amount) GROUP BY city" over 1B rows:
  row store reads all 34 columns of every row
  column store reads only `city` and `amount`, which also compress extremely well (Pune, Pune, Pune…)
```
- Fast scans and aggregations, vectorized execution.
- Bad at single-row updates and point lookups → not a source of truth for an app.

```python
import random

random.seed(1)
cities = ["Pune", "Delhi", "Chennai"]
rows = [{"id": i, "city": random.choice(cities), "amount": random.randint(50, 500),
         **{f"extra_{c}": "x" * 20 for c in range(30)}} for i in range(5_000)]

# Row store: to aggregate, every field of every row is read.
row_fields_read = sum(len(r) for r in rows)

# Column store: only the two needed columns are read.
columns = {name: [r[name] for r in rows] for name in rows[0]}
totals: dict[str, int] = {}
for city, amount in zip(columns["city"], columns["amount"]):
    totals[city] = totals.get(city, 0) + amount
col_fields_read = len(columns["city"]) + len(columns["amount"])

assert totals == {c: sum(r["amount"] for r in rows if r["city"] == c) for c in cities}
# row store: all 33 columns of every row
assert row_fields_read == 33 * len(rows)
# column store: only the 2 columns needed
assert col_fields_read == 2 * len(rows)
```

### OLTP vs OLAP

| | OLTP (online transaction processing) | OLAP (online analytical processing) |
|---|---|---|
| Example query | "Insert order 9001", "get user 42's cart" | "Revenue by city by week for the last 2 years" |
| Rows touched | Few | Millions–billions |
| Storage | Row-oriented (Postgres, MySQL, DynamoDB) | Column-oriented (ClickHouse, BigQuery, Snowflake) |
| Latency target | Milliseconds | Seconds |
| Concurrency | Thousands of small transactions | Fewer, heavy queries |

**Never run heavy analytics on the production OLTP database** — one big query can starve user traffic. Copy data to an OLAP store:

```text
Postgres (OLTP) ──CDC / nightly ETL──► Kafka / S3 ──► ClickHouse / BigQuery (OLAP) ──► dashboards
```


## Replication

### Why

**Replication** = keeping copies of the same data on several machines.
- **Availability:** if the primary dies, a replica takes over.
- **Read scaling:** spread reads across replicas.
- **Latency:** a replica close to users (Mumbai, Frankfurt).
- **Isolation:** run backups and reports on a replica without slowing the primary.

### Leader-follower (primary-replica)

```text
writes ──► Leader (primary) ──WAL stream──► Follower 1 ──► reads
                             └─WAL stream──► Follower 2 ──► reads
```
All writes go to the leader; it streams its log to followers, which replay it. Reads can go to followers.

**Synchronous vs asynchronous — when does the leader say "committed"?**

```text
Synchronous:  client → leader writes → waits for follower's "got it" → OK to client
              + no data loss if the leader dies
              − every write waits for the slowest follower; follower down = writes stall

Asynchronous: client → leader writes → OK to client → (follower catches up a bit later)
              + fast writes
              − leader dies before shipping → its last writes are LOST on failover

Semi-sync:    wait for at least ONE follower; others async      ← common compromise
```

### Replication lag problems

Async followers are usually milliseconds behind, but under load it can be seconds. Three classic bugs:

**1. Read-your-writes violation**

```text
12:00:00.000  User saves new profile photo → leader
12:00:00.050  User's page reloads → read from follower (still 300 ms behind) → OLD photo
              "My change didn't save!" → user saves again
```
Fixes: read the user's **own** data from the leader for a short window after they write (e.g., 5 s, tracked in their session); or remember the write's log position and read only from a replica that has reached it.

**2. Monotonic reads violation** — a user refreshes twice; the first read hits a fresh replica (sees the new comment), the second hits a lagging one (comment gone). Fix: pin each user's reads to one replica (hash user ID → replica).

**3. Consistent-prefix violation** — replies arrive before the question because they were written to different partitions/replicas. Fix: write causally related data through the same partition/sequence.

```python
class Replicated:
    """Leader + one async follower that applies writes after `lag` seconds."""
    def __init__(self, lag: float):
        self.leader, self.follower, self.pending, self.lag = {}, {}, [], lag
        self.last_write_at: dict[str, float] = {}

    def write(self, user, key, value, now):
        self.leader[key] = value
        self.pending.append((now + self.lag, key, value))
        self.last_write_at[user] = now

    def _replicate(self, now):
        due = [p for p in self.pending if p[0] <= now]
        for _, k, v in due:
            self.follower[k] = v
        self.pending = [p for p in self.pending if p[0] > now]

    def read(self, user, key, now, read_your_writes=False):
        self._replicate(now)
        recent_writer = now - self.last_write_at.get(user, -1e9) < 5
        source = self.leader if (read_your_writes and recent_writer) else self.follower
        return source.get(key)

db = Replicated(lag=0.3)
db.write("asha", "photo:asha", "new.jpg", now=0.0)
# stale: replica lag
assert db.read("asha", "photo:asha", now=0.05) is None
# routed to leader
assert db.read("asha", "photo:asha", now=0.05, read_your_writes=True) == "new.jpg"
# others may see old data briefly
assert db.read("ravi", "photo:asha", now=0.05, read_your_writes=True) is None
# replica caught up
assert db.read("ravi", "photo:asha", now=0.5) == "new.jpg"
```

### Failover

When the leader dies, a follower must become the new leader:

```text
1. Detect: no heartbeat from leader for N seconds
2. Choose: the follower with the most up-to-date log (fewest lost writes)
3. Promote it; reconfigure other followers to replicate from it
4. Redirect writes (DNS / proxy / client config) to the new leader
5. When the old leader comes back, it must rejoin as a follower — NOT keep acting as leader
```

**What goes wrong:**
- **Lost writes:** with async replication, writes the old leader acknowledged but never shipped are gone. If those IDs were already used elsewhere (e.g., in a cache), data becomes inconsistent.
- **Split brain:** a network partition makes the old leader *look* dead; a new leader is promoted; both accept writes → conflicting data. Prevent with a consensus system (etcd/ZooKeeper) deciding who is leader, **fencing** (the old leader's writes are rejected by token, [Distributed locks](distributed-systems.md#distributed-locks)), or STONITH ("shoot the other node in the head" — power it off).
- **Timeout too short:** a GC pause or brief network blip triggers a needless failover (which itself causes disruption). Too long: minutes of downtime.

Managed databases automate this: RDS Multi-AZ and Cloud SQL keep a synchronous standby, while Aurora writes to a shared storage layer (4 of 6 copies across 3 AZs) and promotes a replica on top of it. Either way no committed data is lost. Failover typically takes a minute or two for a classic standby instance; newer cluster designs (e.g., RDS Multi-AZ DB clusters, Aurora) advertise well under a minute.

### Multi-leader

Several leaders (typically one per region) each accept writes and replicate to each other.

```text
Mumbai users ──► Leader-Mumbai  ⇄  Leader-Frankfurt ◄── Europe users
                   (both accept writes; changes replicate asynchronously both ways)
```

- **Why:** low write latency in every region; each region keeps working if the link between regions breaks; offline-capable apps (calendar on your phone = a "leader" that syncs later).
- **The cost — write conflicts:** a user edits the same document title in both regions at the same time. Which wins?
  - **Last-write-wins** (by timestamp): simple, silently drops one edit.
  - **Merge** (e.g., union of shopping-cart items).
  - **CRDTs:** data types designed so concurrent updates always merge deterministically (counters, sets, text).
  - **Ask the user** (Git-style conflict).
- Avoid conflicts by design: route each user's writes to their "home" region.

### Leaderless (Dynamo-style)

No leader: the client (or any node acting as coordinator) sends each write to **N** replicas and each read to several replicas.

```text
N = 3 replicas, W = 2, R = 2

write(x = 5) ──► replica A ✓, replica B ✓, replica C ✗ (down)   → 2 acks ≥ W → success
read(x)      ──► replica B (x=5, v2), replica C (x=3, v1)        → 2 replies ≥ R → newest wins → 5
                 (and C gets fixed: "read repair")
```
Because **R + W > N** (2 + 2 > 3), every read set overlaps every write set in at least one replica → the read sees the latest acknowledged write. Details and code in [Quorums](distributed-systems.md#quorums).

Keeping replicas in sync over time:
- **Read repair:** fix stale replicas noticed during reads.
- **Hinted handoff:** if C is down, another node holds C's writes ("hints") and delivers them when C returns.
- **Anti-entropy:** replicas periodically compare **Merkle trees** of their data to find and sync only the differing ranges ([Special data structures](caching-and-search.md#special-data-structures)).

Used by Cassandra, ScyllaDB and Riak, and described in Amazon's 2007 Dynamo paper. The DynamoDB service itself is different: each partition has a Paxos-elected leader.

### When failover goes wrong: GitHub, October 2018

On 21 October 2018, routine network maintenance cut connectivity between a GitHub network hub and their primary US East Coast data center for **43 seconds**. Their automated failover (Orchestrator, managing MySQL) reacted as designed: it promoted database primaries in their US West Coast data center. When connectivity returned, writes had been accepted in **both** places for some clusters, with a few seconds of writes on the old primaries that hadn't replicated. Reconciling that safely took GitHub about **24 hours** of degraded service, restoring from backups and replaying writes.

Everything in [Failover](#failover) shows up in this one incident: a brief partition looks like a failure, failover promotes across regions, writes diverge, and the lost/duplicated writes have to be reconciled by hand. GitHub's post-incident write-up described changing their failover tooling so that a cross-region promotion would no longer happen automatically in a situation like this — a good example of choosing consistency (and some unavailability) over automatic availability.


## Partitioning and sharding

### Terms

- **Partitioning:** splitting one dataset into pieces.
- **Sharding:** putting those pieces on **different machines** (horizontal partitioning across nodes). Each shard holds a subset of rows and handles their reads and writes.
- **Vertical partitioning:** splitting by columns or by feature — move big blob columns out, or move the `orders` tables to their own database.
- Postgres "declarative partitioning" (`orders_2025_01`, `orders_2025_02`) splits a table **within one server** — great for dropping old data and pruning scans, but it's not sharding.

### When to shard

Sharding adds a lot of complexity (cross-shard queries, transactions, rebalancing). Shard only when one machine truly can't cope:
- Data doesn't fit (many TBs), or
- Write throughput exceeds what one primary can handle.

Try first: better indexes and queries → caching → read replicas → bigger machine → archiving old data → splitting by feature (vertical). Many large companies run on a well-tuned single primary + replicas for a long time.

### Strategies

```text
Range:   user_id 1–1M → shard A,  1M–2M → shard B,  2M–3M → shard C
Hash:    shard = hash(user_id) % 4
Directory: lookup table  user_id 42 → shard C   (stored in a small, highly available service + cache)
Geo:     users in India → shard IN, EU → shard EU
```

| Strategy | Pros | Cons |
|---|---|---|
| **Range** | Range scans are efficient ("all orders in May") | **Hotspots**: with time- or auto-increment keys, all new writes go to the last shard |
| **Hash** | Even spread of data and load | Range queries hit every shard; with `% N`, changing N moves almost every key |
| **Consistent hashing** | Adding/removing a node moves only ~1/N of keys | Slightly more complex; needs virtual nodes for balance |
| **Directory** | Full control: move one big tenant to its own shard | The lookup service must be fast and highly available |
| **Geo** | Data residency rules, low latency | Unequal shard sizes |

### Choosing the shard key (most important sharding decision)

A good shard key:
1. Has **high cardinality** (many distinct values) and spreads **load** evenly — not just data.
2. Is present in **most queries**, so a query goes to one shard instead of all of them.
3. **Never changes** for a row (changing it = moving the row between shards).

| System | Good key | Why | Bad key |
|---|---|---|---|
| Chat | `conversation_id` | All messages of a chat together; every chat query includes it | `sender_id` (a conversation spread over shards) |
| E-commerce orders | `user_id` | "My orders" is one shard | `order_date` (today's shard gets all writes) |
| Multi-tenant SaaS | `tenant_id` | Tenant isolation; tenant queries on one shard | — but giant tenants need their own shard |
| URL shortener | `short_code` | Every redirect looks up by code | — |

### Consistent hashing in detail

**The problem with `hash(key) % N`:** going from 4 to 5 servers changes the result for ~80% of keys → a cache cluster suddenly misses on almost everything, or a database must move most of its data.

**Consistent hashing:**
1. Imagine a ring of numbers 0 … 2³² − 1.
2. Hash each **server** to several points on the ring.
3. Hash each **key** to a point; walk clockwise; the first server you meet owns the key.

```text
              0
         S1 ●───────● S2
        /               \
   key k1 ●               ● S3      k1 walks clockwise (upwards) → meets S1 first
        \               /
         S3 ●───────● S1
             (each server appears several times = virtual nodes)

Add S4 at one point → it takes over only the keys between its predecessor and itself.
Every other key stays where it was.
```
- **Virtual nodes:** each physical server gets ~100–200 ring positions → load evens out, a bigger machine can get more positions, and a failed server's keys spread across many servers instead of all landing on one neighbour.
- **Replication:** store each key on the next R **distinct** servers clockwise.

```python
import bisect
import hashlib

def h(s: str) -> int:
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)

class Ring:
    def __init__(self, nodes, vnodes=150):
        self.vnodes, self.ring = vnodes, []
        for n in nodes:
            self.add(n)

    def add(self, node):
        for i in range(self.vnodes):
            bisect.insort(self.ring, (h(f"{node}#{i}"), node))

    def owner(self, key):
        i = bisect.bisect(self.ring, (h(key), ""))
        return self.ring[i % len(self.ring)][1]

keys = [f"user:{i}" for i in range(20_000)]

modulo_before = {k: h(k) % 4 for k in keys}
modulo_after = {k: h(k) % 5 for k in keys}
moved_modulo = sum(modulo_before[k] != modulo_after[k] for k in keys) / len(keys)

ring = Ring(["s1", "s2", "s3", "s4"])
before = {k: ring.owner(k) for k in keys}
ring.add("s5")
after = {k: ring.owner(k) for k in keys}
moved_ring = sum(before[k] != after[k] for k in keys) / len(keys)

load = {n: list(after.values()).count(n) / len(keys) for n in ["s1", "s2", "s3", "s4", "s5"]}
assert moved_modulo > 0.7                       # ~80% of keys move with % N
assert 0.12 < moved_ring < 0.28                 # ~1/5 move with consistent hashing
# vnodes keep load roughly even
assert all(0.12 < share < 0.28 for share in load.values())
# moved keys only go to the new node
assert all(after[k] == "s5" for k in keys if before[k] != after[k])
```

Redis Cluster uses a fixed set of **16,384 hash slots** instead of a ring; nodes own ranges of slots, and rebalancing moves whole slots. Same goal, simpler bookkeeping.

### Problems after sharding

**1. Cross-shard queries.** "Top 10 orders by amount across all users" with orders sharded by `user_id` → ask every shard for its top 10, merge (**scatter-gather**). Slow and fragile at 100 shards. Fix: maintain a separate read model for that query (a search index, an analytics store, a table keyed differently).

**2. Cross-shard transactions.** Moving money between users on different shards can't use one local transaction → design to avoid it, or use a saga / 2PC ([Distributed transactions](distributed-systems.md#distributed-transactions)).

**3. Unique IDs.** Each shard's auto-increment would collide → use Snowflake IDs or UUIDv7 ([Unique ID generation](distributed-systems.md#unique-id-generation)).

**4. Hot partitions.** One key gets disproportionate traffic (a celebrity's posts, a viral product). Fix: **salt** the key — write to `post_likes:9#0 … #9` (10 sub-keys on different shards), read all 10 and sum; or give that key a dedicated shard/cache.

**5. Resharding (adding capacity).**
- **Pre-split into many logical shards** (e.g., 4,096) mapped onto a few physical servers. To scale, move whole logical shards to new servers — no row-level rehashing. This is how Redis Cluster slots and many sharded MySQL setups work.
- **Online migration:** start double-writing to old and new layouts → backfill existing data → verify → switch reads → stop old writes.

### How companies actually sharded

- **Instagram (2012):** thousands of logical shards as PostgreSQL schemas, packed onto a few physical servers, with the shard number embedded in each ID ("Sharding & IDs at Instagram").
- **Pinterest (2015, "Sharding Pinterest: How we scaled our MySQL fleet"):** the same two ideas on MySQL — many virtual shards mapped onto fewer machines, and 64-bit IDs that encode the shard ID, so any object ID can be routed without a lookup. They deliberately avoided cross-shard joins and kept the design simple enough to operate.
- **Notion (2021, "Herding elephants: Lessons learned from sharding Postgres at Notion"):** they split their single Postgres into 480 logical shards across 32 physical databases, sharding by workspace so a workspace's data stays together. The interesting part is the migration: double-writing to old and new databases, backfilling, verifying, then cutting over — the online resharding recipe from [Problems after sharding](#problems-after-sharding).
- **Figma (2023–2024):** first split their database *vertically* (moving groups of tables to separate Postgres instances), and only when the largest tables outgrew a single machine did they shard *horizontally*, building a proxy layer that routes queries by shard key. A good illustration of the "try simpler things first" ordering in [When to shard](#when-to-shard).

The repeated pattern: **many logical shards on fewer machines**, a shard key that matches how the product is used (user, workspace), IDs or a lookup that make routing trivial, and a careful online migration.


## Storage: block, file, object, data lake, warehouse

**Three kinds of storage:**

| Type | What it is | Accessed by | Examples | Use for |
|---|---|---|---|---|
| **Block** | A raw virtual disk attached to one machine | The OS (formatted with a filesystem) | EBS, local NVMe SSD | Databases, OS disks — low latency, random writes |
| **File** | A shared filesystem with folders, mounted by many machines | File paths (NFS/SMB) | EFS, NFS, Filestore | Shared files, legacy apps |
| **Object** | A flat namespace of objects: key → bytes + metadata | HTTP API (`PUT /bucket/key`) | S3, GCS, Azure Blob, R2 | Images, video, backups, logs, data lakes, static websites |

**Object storage in practice (S3):**
- **Durable and cheap:** data is replicated / erasure-coded across data centers (S3 advertises 11 nines of durability). Pennies per GB-month.
- **Whole-object operations:** you can't update byte 500 of an object in place; you upload a new version.
- **Strongly consistent** read-after-write on S3 today; listing millions of keys is slow → keep your own metadata index (DB table of files).
- **Storage classes + lifecycle rules:** hot (Standard) → infrequent access after 30 days → archive (Glacier) after a year → delete after 7 years.

**Uploads and downloads should bypass your app servers.** Streaming 2 GB videos through API servers wastes their bandwidth and memory. Instead the server hands out **pre-signed URLs**:

```text
1. App: POST /videos → API server checks auth/quota → creates a DB row (status=UPLOADING)
                     → signs a URL valid for 15 min: PUT https://bucket.s3…/raw/9001.mp4?X-Amz-Signature=…
2. App uploads the file DIRECTLY to S3 using that URL
   (multipart for big files: parallel 8 MB parts, retry only the failed parts)
3. S3 emits "object created" event → processing pipeline (transcode, thumbnails)
4. Downloads: API returns a signed GET URL (or a signed CDN URL) that expires
```

The signature is an HMAC over the method, path and expiry using a secret only the server and S3/CDN know. They can verify it; clients can't forge it or extend the expiry:

```python
import hashlib
import hmac
from urllib.parse import parse_qs, urlencode, urlparse

SECRET = b"storage-signing-key"

def sign_url(method: str, path: str, expires_at: int) -> str:
    sig = hmac.new(SECRET, f"{method}\n{path}\n{expires_at}".encode(), hashlib.sha256).hexdigest()
    return f"https://cdn.example.com{path}?" + urlencode({"expires": expires_at, "sig": sig})

def verify(method: str, url: str, now: int) -> bool:
    u = urlparse(url)
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    if now > int(q["expires"]):
        return False
    expected = hmac.new(SECRET, f"{method}\n{u.path}\n{q['expires']}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, q["sig"])

url = sign_url("GET", "/videos/9001/master.m3u8", expires_at=1_000)
assert verify("GET", url, now=900)
# expired
assert not verify("GET", url, now=1_001)
# tampered expiry
assert not verify("GET", url.replace("expires=1000", "expires=9999"), now=900)
# different video
assert not verify("GET", url.replace("/9001/", "/9002/"), now=900)
```

**Distributed file systems (HDFS):** files split into large blocks (128 MB) replicated 3× across data nodes; a name node keeps the metadata (which blocks make up which file, where they live). Designed for huge sequential batch reads, with compute scheduled next to the data.

**Data lake vs warehouse vs lakehouse:**

```text
Sources (OLTP DBs via CDC, events, logs, files)
        │
        ▼
Data lake (S3/GCS): raw + cleaned files in Parquet/JSON — cheap, any format, schema-on-read
        │  Spark / dbt transformations
        ▼
Warehouse (Snowflake/BigQuery/Redshift): modeled tables, fast SQL for BI — schema-on-write
```
- **Lakehouse** (Delta Lake, Apache Iceberg, Hudi): table formats that add ACID transactions, schema evolution and time travel *on top of* lake files → one copy of data serves both data science and SQL BI.
- **ETL vs ELT:** transform before loading (classic) vs load raw first and transform inside the warehouse (modern, with dbt).


**Batch processing (MapReduce → Spark):** split the data into partitions, process them in parallel, regroup by key, combine:

```text
map:     each worker reads its chunk, emits (key, value) pairs     ("pune", 1), ("delhi", 1) …
shuffle: all pairs with the same key are sent to the same reducer   pune → reducer 1
reduce:  combine values per key                                      ("pune", 41_230)
```

```python
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

orders = [("pune", 120), ("delhi", 300), ("pune", 80), ("chennai", 50), ("delhi", 70), ("pune", 10)]
# data split across 3 "workers"
chunks = [orders[0:2], orders[2:4], orders[4:6]]

def map_phase(chunk):                                              # runs in parallel
    return [(city, amount) for city, amount in chunk]

def shuffle(mapped):                                               # group by key
    groups = defaultdict(list)
    for pairs in mapped:
        for k, v in pairs:
            groups[k].append(v)
    return groups

def reduce_phase(item):
    city, amounts = item
    return city, sum(amounts)

with ThreadPoolExecutor(3) as pool:
    mapped = list(pool.map(map_phase, chunks))
    totals = dict(pool.map(reduce_phase, shuffle(mapped).items()))
assert totals == {"pune": 210, "delhi": 370, "chennai": 50}
```
Spark keeps intermediate data in memory across steps (instead of writing to disk between map and reduce like classic MapReduce), which makes multi-step jobs much faster.

### When object storage went down: S3, 28 February 2017

An engineer debugging a slow billing system in AWS's US-East-1 region ran a command meant to remove a small number of S3 servers. A typo removed far more, including servers for subsystems S3 needed to function. S3 in that region was unavailable for roughly four hours — and because so many services (including parts of AWS itself, like the status dashboard's icons) depended on S3 there, the impact spread widely.

AWS's follow-up changed the tool to remove capacity more slowly and refuse to take a subsystem below its minimum safe size. Two lessons for design interviews: even "eleven nines of durability" says nothing about **availability**, and a single region is a single failure domain — critical systems need a plan for a region-level outage.
