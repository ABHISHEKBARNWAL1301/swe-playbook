# Caching, search and special data structures

Cache patterns and invalidation, search engines and inverted indexes, and the data structures used at scale.

## Contents

- [Caching](#caching)
  - [Where caches live](#where-caches-live)
  - [Read and write patterns](#read-and-write-patterns)
  - [Eviction policies](#eviction-policies)
  - [Cache problems you must know](#cache-problems-you-must-know)
  - [Redis in depth](#redis-in-depth)
  - [Cache consistency strategies (pick per data type)](#cache-consistency-strategies-pick-per-data-type)
  - [When the cache takes down the database](#when-the-cache-takes-down-the-database)
- [Search](#search)
  - [Inverted index](#inverted-index)
  - [Relevance scoring](#relevance-scoring)
  - [Elasticsearch architecture](#elasticsearch-architecture)
  - [Autocomplete approaches](#autocomplete-approaches)
- [Special data structures](#special-data-structures)
  - [Bloom filter — "have I seen this before?" without storing everything](#bloom-filter--have-i-seen-this-before-without-storing-everything)
  - [HyperLogLog — count unique items in ~12 KB](#hyperloglog--count-unique-items-in-12-kb)
  - [Count-Min Sketch — approximate frequency of each item in a stream](#count-min-sketch--approximate-frequency-of-each-item-in-a-stream)
  - [Geohash — turn a location into a string where nearby places share a prefix](#geohash--turn-a-location-into-a-string-where-nearby-places-share-a-prefix)
  - [Merkle tree — find which part of two huge datasets differs](#merkle-tree--find-which-part-of-two-huge-datasets-differs)
  - [Other structures worth naming](#other-structures-worth-naming)

---

## Caching

A cache keeps a copy of data somewhere faster than where it normally lives. Reading from memory takes ~100 ns; from Redis over the network ~0.5 ms; from a database query ~1–10 ms; from another service 10–100 ms.

### Where caches live

```text
Browser cache ─► CDN ─► API gateway / reverse proxy cache ─► App server
                                                               │
                  ┌────────────────────────────────────────────┘
                  ├─ in-process cache (dict/LRU in RAM)    ~100 ns
                  ├─ distributed cache (Redis/Memcached)   ~0.5 ms
                  └─ database (+ its own buffer pool)      ~1–10 ms
```

| Layer | Shared by | Good for | Watch out |
|---|---|---|---|
| Browser | One user | Static assets, user's own data | You can't purge it — use versioned URLs |
| CDN | All users near an edge | Public content | Never cache personalized data |
| In-process | One server instance | Hottest small data (config, feature flags, top products) | Each instance has its own copy → inconsistent across instances; memory per instance |
| Distributed (Redis) | All app servers | Sessions, computed results, DB rows | Network hop; must handle Redis being down |

### Read and write patterns

**Cache-aside (lazy loading) — the default:**

```text
READ                                         WRITE
app: GET user:42 from Redis                  1. UPDATE users SET … WHERE id = 42
  hit  → return it                           2. DEL user:42 from Redis
  miss → SELECT … FROM users WHERE id = 42      (database first, then invalidate)
         SET user:42 <row> EX 300
         return it
```

**Why delete on write instead of updating the cache?** Two writers can update the cache in the wrong order:

```text
time →   Writer A: DB = 1 ............................. cache = 1   (A was slow)
         Writer B:        DB = 2 ── cache = 2
Result: DB = 2, cache = 1  → stale until TTL expires (or forever without a TTL)
```
Deleting is order-independent: the next reader loads whatever the DB has now.

A smaller race remains even with delete: a reader misses, reads the old value from the DB, the writer updates the DB and deletes the key, then the reader writes the old value into the cache. TTLs bound how long that lasts; "delayed double delete" (delete again ~1 s later) or version numbers shrink it further.

```python
class DB:
    def __init__(self): self.rows = {"user:42": "v1"}

class Cache:
    def __init__(self): self.data = {}

def run(update_cache_on_write: bool) -> tuple[str, str]:
    db, cache = DB(), Cache()
    # Two writers interleave: A writes DB, B writes DB + cache, then A writes cache.
    db.rows["user:42"] = "A"
    db.rows["user:42"] = "B"
    if update_cache_on_write:
        cache.data["user:42"] = "B"
        cache.data["user:42"] = "A"           # A's slow cache update lands last
    else:
        cache.data.pop("user:42", None)        # B invalidates
        cache.data.pop("user:42", None)        # A invalidates
    # next reader (cache-aside)
    value = cache.data.get("user:42") or db.rows["user:42"]
    return db.rows["user:42"], value

assert run(update_cache_on_write=True) == ("B", "A")    # stale read
assert run(update_cache_on_write=False) == ("B", "B")   # correct
```

**Other patterns:**

| Pattern | How it works | When to use | Risk |
|---|---|---|---|
| Read-through | The cache library itself loads from DB on a miss | Same as cache-aside, cleaner code | — |
| Write-through | Every write goes to cache **and** DB synchronously | Data is read right after it's written | Slower writes; caches data nobody reads |
| Write-back (write-behind) | Write to cache only; a background job flushes to DB in batches | Very high write rates: view counters, likes, analytics | **Data loss** if the cache dies before flushing |
| Write-around | Write to DB only; cache fills on the next read | Data rarely re-read soon after writing (logs, archives) | First read is a miss |
| Refresh-ahead | Refresh hot keys shortly before they expire | Predictable hot data (home page) | Wasted refreshes for keys that went cold |

**Write-back example:** a video's view count gets 50,000 increments per second. Updating the DB row each time would melt it. Instead `INCR views:video9` in Redis, and every 10 s a job does `UPDATE videos SET views = views + <delta>`. Losing a few seconds of counts in a crash is acceptable; losing a payment is not — so never use write-back for money.

### Eviction policies

A cache has limited memory. When it's full, something must go:

- **LRU (least recently used):** evict what nobody has touched for the longest time. Good default — recent popularity predicts near-future popularity.
- **LFU (least frequently used):** evict what's been used least often. Protects long-term favourites from being flushed by a one-time scan, but needs frequency decay so yesterday's viral item doesn't stay forever.
- **FIFO / random:** cheap; random eviction is surprisingly decent.
- **TTL (time to live):** entries expire after a fixed time regardless of use. Always set one — it's your safety net against stale data and bugs.

```text
LRU with capacity 3:   get A, get B, get C        → [A, B, C]        (left = least recent)
                       get A                       → [B, C, A]
                       put D (full)                → evict B → [C, A, D]
```

Redis offers `allkeys-lru`, `allkeys-lfu`, `volatile-ttl` and others; they're approximate (sample a few keys, evict the best candidate) because exact LRU across millions of keys costs too much memory.

### Cache problems you must know

**1. Cache stampede (thundering herd).** A very hot key (home page feed) expires. In the next 50 ms, 10,000 requests all miss and all query the database at once → database falls over.

Fixes:
- **Single-flight / request coalescing:** only the first request rebuilds the value; the others wait for its result (or serve the slightly stale old value).
- **Jittered TTLs:** `ttl = 300 + random(0, 60)` so many keys don't expire at the same moment.
- **Early (probabilistic) refresh:** refresh shortly before expiry.
- **Never expire the hottest keys;** refresh them in the background.

```python
import threading
import time

class SingleFlightCache:
    """Only one thread loads a missing key; concurrent requests for it wait for that result."""
    def __init__(self, loader):
        self.loader, self.data = loader, {}
        self.lock = threading.Lock()
        self.inflight: dict[str, threading.Event] = {}

    def get(self, key):
        while True:
            with self.lock:
                if key in self.data:
                    return self.data[key]
                event = self.inflight.get(key)
                if event is None:                      # I'm the leader for this key
                    event = self.inflight[key] = threading.Event()
                    leader = True
                else:
                    leader = False
            if not leader:
                # follower: wait, then re-check the cache
                event.wait()
                continue
            try:
                value = self.loader(key)
                with self.lock:
                    self.data[key] = value
                return value
            finally:
                with self.lock:
                    del self.inflight[key]
                event.set()

db_queries = []
def slow_db_load(key):
    db_queries.append(key)
    time.sleep(0.05)
    return f"value-of-{key}"

cache = SingleFlightCache(slow_db_load)
results = []
threads = [threading.Thread(target=lambda: results.append(cache.get("home_feed"))) for _ in range(50)]
for t in threads: t.start()
for t in threads: t.join()
assert len(results) == 50 and set(results) == {"value-of-home_feed"}
# 50 concurrent misses → 1 database query
assert db_queries == ["home_feed"]
```

**2. Cache penetration.** Requests for keys that **don't exist** (`GET /users/99999999`, often an attack) always miss the cache and always hit the DB.
Fixes: cache the "not found" result with a short TTL; put a **Bloom filter** of existing IDs in front ([Special data structures](#special-data-structures)); validate inputs.

**3. Cache avalanche.** Many keys expire together (they were all loaded at startup with the same TTL), or the whole cache cluster restarts → a flood of misses.
Fixes: jittered TTLs; replicated cache; warm the cache before taking traffic; rate-limit and circuit-break DB access so the DB survives.

**4. Hot key.** One key gets a huge share of traffic (a celebrity's profile, the flash-sale item) → the one Redis shard that owns it saturates while others idle.
Fixes: keep a copy in each app server's **in-process cache** for a few seconds; or replicate it under several keys (`item:9#1 … item:9#8`) and read a random copy.
The same trick for **write-hot counters** (a viral post's like count): see [Problem: Distributed counter (likes, views)](hld-problems.md#problem-distributed-counter-likes-views).

**5. Big key.** A 20 MB list in one key → every read moves 20 MB and blocks single-threaded Redis.
Fixes: split it (paginate, hash by sub-key), compress, store blobs in object storage and cache only metadata.

**6. Stale data.** The cache disagrees with the DB.
Fixes: TTLs sized to how stale each data type may be; event-driven invalidation (CDC → delete keys); critical reads (balance, checkout price, inventory at purchase) go to the DB.

### Redis in depth

**Why it's fast:** all data in memory; a single thread executes commands one at a time (no locks, no context switches); efficient data structures; I/O threads handle networking in newer versions.

**Consequence of single-threaded execution:** every single command is **atomic** — two clients' `INCR counter` never interleave. But one slow command (`KEYS *` over 10M keys, `SMEMBERS` of a huge set) blocks everyone → use `SCAN`, paginate.

**Data structures and what they're for:**

| Type | Example | Use |
|---|---|---|
| String | `SET session:abc {...} EX 3600`, `INCR views:9` | Cached objects, counters, simple locks (`SET lock:x token NX PX 30000`) |
| Hash | `HSET user:42 name Asha city Pune` | Objects you update field by field |
| List | `LPUSH recent:42 item9`, `LTRIM recent:42 0 99` | Recent items, simple queues |
| Set | `SADD online_users 42` | Unique members, tags, "who liked" |
| **Sorted set** | `ZADD leaderboard 1500 asha`, `ZREVRANGE leaderboard 0 9` | Leaderboards, timelines, delay queues (score = run time), sliding-window rate limits |
| Bitmap | `SETBIT active:2025-05-01 42 1` | Daily active flags for millions of users in a few MB |
| HyperLogLog | `PFADD visitors:home ip1 ip2` → `PFCOUNT` | Approximate unique counts in 12 KB |
| Geo | `GEOADD drivers 77.59 12.97 d1` → `GEOSEARCH …` | Nearby search |
| Stream | `XADD orders * id 42` + consumer groups | Lightweight event log / queue |
| Pub/Sub | `PUBLISH chat:room1 "hi"` | Fire-and-forget fan-out (messages lost if nobody listens) |

**Multi-step atomic logic:** a Lua script (runs without interleaving), or `WATCH` + `MULTI/EXEC` (optimistic: `EXEC` aborts if the watched key changed, then you retry). Plain `MULTI/EXEC` only queues commands, so it can't read a value and branch on it. Example: "decrement stock only if > 0" must be one script, otherwise two clients can both see stock = 1.

**Persistence (if you need data to survive restarts):**
- **RDB snapshots:** fork and write the whole dataset every N minutes. Compact, fast restarts, but you lose everything since the last snapshot.
- **AOF (append-only file):** log every write; `fsync` every second → lose at most ~1 s. Bigger files; rewritten in the background.
- Pure caches often disable both — the DB is the source of truth.

**High availability:**
- **Replication:** a primary streams writes to replicas **asynchronously** → a failover can lose the last writes.
- **Sentinel:** monitors primaries and promotes a replica on failure.
- **Redis Cluster:** data split into **16,384 hash slots** (`CRC16(key) mod 16384`), each owned by one primary (+ replicas). Clients cache the slot map and follow `MOVED` redirects when slots move. Multi-key operations need all keys in one slot → **hash tags**: `{user:42}:cart` and `{user:42}:profile` hash only the `user:42` part.

**Memcached vs Redis:** Memcached is a simpler, multi-threaded key → string cache (great at pure caching); Redis adds data structures, persistence, replication, scripting, pub/sub.

### Cache consistency strategies (pick per data type)

Ask for each piece of data: **how stale may it be, and what does a wrong value cost?**

| Data | Staleness allowed | Strategy |
|---|---|---|
| Restaurant description, product details | Minutes | Cache-aside, TTL 5–60 min, delete on update |
| Prices, stock shown on listing pages | Seconds | Short TTL (10–30 s) or event-driven invalidation (DB change → CDC → delete key) |
| Price/stock at checkout, account balance | None | **Read the database.** Cache is only for display |
| User's own profile right after editing | None for that user | Read-your-writes: update/delete the cache in the same request, or bypass cache for that user briefly |
| Feed, likes count, view count | Seconds–minutes | Long TTL, write-back counters |
| Feature flags, config | Seconds | In-process cache refreshed every N seconds |

**Event-driven invalidation pipeline:**

```text
App writes Postgres ──► WAL ──► CDC (Debezium) ──► Kafka "products" ──► invalidator ──► DEL product:42
```
No dual-write in application code, and every change (including ones made by scripts/admin tools) invalidates the cache.

### When the cache takes down the database

On 23 September 2010, Facebook was down for about two and a half hours. An automated system that checked configuration values found what it considered an invalid value in the cache and "fixed" it by deleting the cached entry and querying the database. But the invalid value was also in the database, so every client that read it repeated the cycle — tens of thousands of queries per second hitting the database cluster, which collapsed; and as it collapsed, more errors triggered more fixes. They had to take the site offline to break the feedback loop.

It's the cache stampede and avalanche problems from this chapter at their worst, and the fixes are the same ones: limit how many clients can rebuild a key at once (single-flight, leases), make error handling back off instead of retrying harder, and protect the database with rate limits and circuit breakers so a cache problem can't become a database problem.


## Search

### Inverted index

`SELECT * FROM products WHERE description LIKE '%running shoes%'` scans every row and can't rank results. Search engines flip the data around: instead of document → words, they store **word → documents**.

```text
Documents:
  d1: "Nike running shoes for men"
  d2: "Waterproof trail running shoe"
  d3: "Leather office shoes"

Analysis (lowercase, split, stem "shoes"→"shoe", "running"→"run", drop "for"):
  d1 → [nike, run, shoe, men]     d2 → [waterproof, trail, run, shoe]     d3 → [leather, office, shoe]

Inverted index (term → posting list of doc ids):
  run   → [d1, d2]
  shoe  → [d1, d2, d3]
  trail → [d2]
  …

Query "running shoes" → analyzed to [run, shoe] → intersect posting lists → {d1, d2} → score → rank
```
- Lookups are by term → fast regardless of corpus size.
- The **same analyzer** must run on documents and queries (otherwise "Shoes" never matches "shoe").
- Analyzers can also add **synonyms** ("sneakers" ↔ "shoes"), handle languages, and split identifiers.

```python
import math
import re
from collections import Counter, defaultdict

STOP = {"for", "the", "a", "of"}

# toy stemmer; real engines use Porter/Snowball
def stem(word: str) -> str:
    if word.endswith("ning"):
        return word[:-4]                         # running → run
    if word.endswith("s") and len(word) > 3:
        return word[:-1]                         # shoes → shoe
    return word

def analyze(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [stem(w) for w in words if w not in STOP]

class InvertedIndex:
    def __init__(self, docs: dict[str, str]):
        self.docs = {d: analyze(t) for d, t in docs.items()}
        self.postings = defaultdict(set)
        for d, terms in self.docs.items():
            for term in terms:
                self.postings[term].add(d)

    def search(self, query: str) -> list[str]:
        terms = analyze(query)
        candidates = set.intersection(*(self.postings.get(t, set()) for t in terms)) if terms else set()
        n = len(self.docs)
        # TF-IDF: rare matching terms count more
        def score(d):
            tf = Counter(self.docs[d])
            return sum(tf[t] / len(self.docs[d]) * math.log(n / len(self.postings[t])) for t in terms)
        return sorted(candidates, key=score, reverse=True)

idx = InvertedIndex({
    "d1": "Nike running shoes for men",
    "d2": "Waterproof trail running shoe",
    "d3": "Leather office shoes",
})
assert idx.postings["shoe"] == {"d1", "d2", "d3"} and idx.postings["run"] == {"d1", "d2"}
assert set(idx.search("Running Shoes")) == {"d1", "d2"}
assert idx.search("trail shoes") == ["d2"]
```

### Relevance scoring

Finding matches is easy; **ranking** them is the real work.

- **TF (term frequency):** a document mentioning "dosa" 5 times is probably more about dosa than one mentioning it once.
- **IDF (inverse document frequency):** a word in every document ("the", "buy") says little; a rare word ("dosa") says a lot. `idf = log(N / docs_containing_term)`.
- **TF-IDF** = TF × IDF.
- **BM25** (the default in Elasticsearch/Lucene) improves TF-IDF:
  - **Saturation:** the 10th mention adds much less than the 2nd (TF can't be gamed by repeating words).
  - **Length normalization:** a match in a short title counts more than a match in a 5,000-word page.
- **Field boosts:** a match in `title` worth 3× a match in `description`.
- **Business signals:** combine text relevance with popularity, rating, recency, availability, margin (`function_score`), or a learned ranking model (learning-to-rank) trained on clicks.
- **Semantic (vector) search** matches meaning, not words ("cheap sneakers" ↔ "budget running shoes"). **Hybrid search** runs both and merges the rankings — see [Searching: choices and trade-offs](ai-engg.md#searching-choices-and-trade-offs).

### Elasticsearch architecture

```text
Index "products" = 3 primary shards × 1 replica each, spread over 3 nodes

node-1: P0  R1          node-2: P1  R2          node-3: P2  R0
(P = primary shard, R = replica of another node's primary; each shard is a full Lucene index)
```

**Writing a document:**
```text
PUT /products/_doc/42  → shard = hash(42) % 3 = P1 (node-2)
P1: write to in-memory buffer + translog (durability) → forward to replica R1 → ack
every ~1 s "refresh": buffer becomes a new immutable SEGMENT → now searchable  (near real-time)
background "merge": small segments combined into bigger ones; deleted docs purged
```
- Because the shard is chosen with `% number_of_primaries`, **the primary shard count is fixed** at index creation. Changing it means reindexing into a new index (or split/shrink APIs).
- An update = mark the old version deleted + index a new version.

**Searching:**
```text
query → any node becomes the COORDINATOR
  scatter: send to one copy (primary or replica) of every shard
  each shard returns its top 10 doc ids + scores
  gather: coordinator merges to the global top 10, then fetches those 10 documents
```
- More replicas → more read throughput and failover. More shards → more parallelism but more scatter-gather overhead (too many tiny shards hurts; aim ~10–50 GB per shard).

**Mappings (schema):**
- `text` fields are analyzed for full-text search (`description`).
- `keyword` fields are exact values for filters, sorting and aggregations (`brand`, `category`, `sku`).
- Numeric/date fields for ranges.
- **Filter context** (`brand = Nike`, `price < 2000`) doesn't score and is cached → fast; **query context** (`match: "running shoes"`) is scored.
- **Aggregations** compute facets ("Nike (120), Adidas (95)…", price buckets).

**Elasticsearch is a secondary index, not the source of truth:**

```text
Postgres (source of truth) ──CDC/Kafka──► indexer ──bulk API──► Elasticsearch
Need a mapping change? Create products_v2, reindex from Postgres, catch up from Kafka,
then atomically switch the alias "products" → products_v2. Zero downtime.
```

### Autocomplete approaches

As the user types "iph", show "iphone 15", "iphone 15 pro", … within ~50 ms.

**1. Trie with precomputed top-K at each node** — a prefix tree where every node stores its best completions, so a lookup is just walking the prefix:

```text
(root)
  └ i
     └ p
        └ h  top-3: [iphone 15 (9800), iphone 15 pro (7600), iphone charger (3100)]
           └ o …
```

```python
import heapq

class AutocompleteTrie:
    def __init__(self, k=3):
        self.k, self.root = k, {}

    def add(self, phrase: str, popularity: int):
        node = self.root
        for ch in phrase:
            node = node.setdefault(ch, {})
            top = node.setdefault("__top", [])
            top.append((popularity, phrase))
            # keep only the best K per prefix
            node["__top"] = heapq.nlargest(self.k, top)

    def suggest(self, prefix: str) -> list[str]:
        node = self.root
        for ch in prefix:
            if ch not in node:
                return []
            node = node[ch]
        return [phrase for _, phrase in node["__top"]]

t = AutocompleteTrie()
for phrase, pop in [("iphone 15", 9800), ("iphone 15 pro", 7600), ("iphone charger", 3100),
                    ("ipad air", 5000), ("iphone case", 2000)]:
    t.add(phrase, pop)
assert t.suggest("iph") == ["iphone 15", "iphone 15 pro", "iphone charger"]
assert t.suggest("ip") == ["iphone 15", "iphone 15 pro", "ipad air"]
assert t.suggest("xyz") == []
```
Built offline from query logs (counts with time decay), shipped to serving nodes as a snapshot.

**2. Edge n-grams** at index time: "iphone" is indexed as "i", "ip", "iph", "ipho", … so a prefix query is a normal term lookup. Works inside Elasticsearch with filters.

**3. Completion suggester** (Elasticsearch): an in-memory FST built for very fast prefix lookups.

Full design (trending, personalization, CDN caching of short prefixes) in [Problem: Typeahead / search autocomplete](hld-problems.md#problem-typeahead--search-autocomplete).


## Special data structures

These trade a little accuracy for huge savings in memory or time. Each solves a specific system-design problem.

### Bloom filter — "have I seen this before?" without storing everything

A bit array of m bits + k hash functions.
- **Add(x):** set the k bits at `hash_i(x) % m`.
- **Contains(x):** if any of the k bits is 0 → **definitely not present**. If all are 1 → **probably present** (could be a false positive: other items set those bits).

```text
m = 16 bits, k = 3
add "apple"  → bits 2, 7, 11  set
add "mango"  → bits 4, 7, 13  set
check "grape" → bits 2, 9, 13 → bit 9 is 0 → definitely NOT in set (no disk lookup needed)
check "kiwi"  → bits 4, 11, 13 → all 1 → "maybe" → false positive (never added)
```

**Used for:** LSM storage engines (skip SSTables that can't contain a key), guarding against cache penetration (reject IDs that don't exist), "has this URL already been crawled?", "has this user seen this recommendation?". No deletes (a counting Bloom filter supports them).

**Sizing:** false-positive rate ≈ (1 − e^(−kn/m))^k; best k ≈ (m/n)·ln 2. About **10 bits per item gives ~1% false positives** — 100M items in ~120 MB instead of GBs.

```python
import hashlib
import math

class BloomFilter:
    def __init__(self, expected_items: int, fp_rate: float):
        self.m = math.ceil(-expected_items * math.log(fp_rate) / math.log(2) ** 2)
        self.k = max(1, round(self.m / expected_items * math.log(2)))
        self.bits = bytearray(self.m // 8 + 1)

    def _positions(self, item: str):
        digest = hashlib.sha256(item.encode()).digest()
        h1, h2 = int.from_bytes(digest[:8], "big"), int.from_bytes(digest[8:16], "big")
        # double hashing → k positions
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def add(self, item: str):
        for p in self._positions(item):
            self.bits[p // 8] |= 1 << (p % 8)

    def might_contain(self, item: str) -> bool:
        return all(self.bits[p // 8] & (1 << (p % 8)) for p in self._positions(item))

bf = BloomFilter(expected_items=10_000, fp_rate=0.01)
for i in range(10_000):
    bf.add(f"user:{i}")
# no false negatives, ever
assert all(bf.might_contain(f"user:{i}") for i in range(10_000))
fp = sum(bf.might_contain(f"other:{i}") for i in range(20_000)) / 20_000
# ~1% FP with < 10 bits per item
assert fp < 0.02 and bf.m / 10_000 < 10
```

### HyperLogLog — count unique items in ~12 KB

"How many unique visitors today?" A set of 100M user IDs needs GBs. HyperLogLog estimates it with **~1% error in 12 KB** (Redis `PFADD` / `PFCOUNT`).

**Intuition:** hash each item to random bits. Seeing a hash that starts with 20 zero bits is about a 1-in-a-million event — if you've seen one, you've probably seen around a million distinct items. HLL splits hashes into many buckets, keeps the longest zero-run per bucket, and averages them for a stable estimate. HLLs can be **merged** (union of today's and yesterday's visitors) by taking the max per bucket.

### Count-Min Sketch — approximate frequency of each item in a stream

"How many times has hashtag X been used in the last hour?" for millions of hashtags.
- A small 2D array: d rows × w counters, a hash function per row.
- **Add(x):** increment one counter in each row.
- **Count(x):** take the **minimum** of x's counters (other items may have added to them, never subtracted) → **never underestimates**, may overestimate slightly.
- With a small heap it tracks the **top-K heavy hitters** (trending topics) in fixed memory.

```python
import hashlib
import heapq

class CountMinSketch:
    def __init__(self, width=500, depth=4):
        self.w, self.d = width, depth
        self.table = [[0] * width for _ in range(depth)]

    def _cols(self, item):
        return [int(hashlib.md5(f"{row}:{item}".encode()).hexdigest(), 16) % self.w for row in range(self.d)]

    def add(self, item, count=1):
        for row, col in enumerate(self._cols(item)):
            self.table[row][col] += count

    def estimate(self, item):
        return min(self.table[row][col] for row, col in enumerate(self._cols(item)))

cms = CountMinSketch()
true_counts = {"#ipl": 5000, "#budget": 1200, "#monsoon": 800}
true_counts.update({f"#tag{i}": 3 for i in range(2000)})        # long tail of rare tags
for tag, n in true_counts.items():
    cms.add(tag, n)
# never underestimates
assert all(cms.estimate(t) >= n for t, n in true_counts.items())
assert abs(cms.estimate("#ipl") - 5000) / 5000 < 0.05
top3 = heapq.nlargest(3, true_counts, key=cms.estimate)
# heavy hitters found
assert top3 == ["#ipl", "#budget", "#monsoon"]
```

### Geohash — turn a location into a string where nearby places share a prefix

Repeatedly halve the longitude and latitude ranges, writing 1 for "upper half" and 0 for "lower half" (alternating lng/lat), then encode every 5 bits as a base-32 character.

```text
Bangalore (12.97, 77.59) → "tdr1v…"      precision 5 ≈ 4.9 km × 4.9 km cell
                                          precision 6 ≈ 1.2 km × 0.6 km
                                          precision 7 ≈ 150 m × 150 m
"Restaurants within 1 km" → take the user's precision-5 cell + its 8 neighbours
                            (a cell's shortest side must be ≥ the radius; precision 6 is only ~0.6 km tall)
→ WHERE geohash LIKE 'tdr1v%' OR … (any DB index on a string works) → exact distance filter
```
- Why neighbours too: two places 10 m apart can sit on opposite sides of a cell border with different prefixes.

```python
BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"

def geohash(lat: float, lng: float, precision: int = 6) -> str:
    lat_rng, lng_rng = [-90.0, 90.0], [-180.0, 180.0]
    bits, out, even = [], [], True
    while len(out) < precision:
        rng, val = (lng_rng, lng) if even else (lat_rng, lat)
        mid = (rng[0] + rng[1]) / 2
        if val >= mid:
            bits.append(1); rng[0] = mid
        else:
            bits.append(0); rng[1] = mid
        even = not even
        if len(bits) == 5:
            out.append(BASE32[int("".join(map(str, bits)), 2)])
            bits = []
    return "".join(out)

mg_road, brigade_road, mumbai = geohash(12.9756, 77.6066), geohash(12.9719, 77.6070), geohash(19.0760, 72.8777)
# ~400 m apart → share a long prefix
assert mg_road[:5] == brigade_road[:5]
# different cities → differ early
assert mg_road[:2] != mumbai[:2]
assert geohash(57.64911, 10.40744, 11) == "u4pruydqqvj"   # standard reference example
```

**Quadtree:** recursively split a square into 4 until each cell has ≤ K points → small cells downtown, huge cells over the ocean (adapts to density). **H3 (Uber) / S2 (Google):** hierarchical hexagon/square cells on a sphere; hexagons have equidistant neighbours, nice for ride-hailing.

### Merkle tree — find which part of two huge datasets differs

Hash each data block, then hash pairs of hashes up to a single **root hash**. Two replicas compare roots: equal → identical, done. Different → compare the two children, and only descend into subtrees whose hashes differ.

```text
                root = H(H12 + H34)
              /                     \
       H12 = H(H1+H2)          H34 = H(H3+H4)
        /        \               /        \
    H(block1) H(block2)     H(block3)  H(block4)

1M blocks, 1 differs → about 2 comparisons per level × 20 levels ≈ 40 hash comparisons,
instead of comparing 1M blocks
```
**Used for:** replica anti-entropy in Cassandra/DynamoDB, Git, IPFS, blockchains, verifying downloads.

```python
import hashlib

def H(b: bytes) -> bytes:
    return hashlib.sha256(b).digest()

def build(blocks: list[bytes]) -> list[list[bytes]]:
    level = [H(b) for b in blocks]
    tree = [level]
    while len(level) > 1:
        level = [H(level[i] + level[i + 1 if i + 1 < len(level) else i]) for i in range(0, len(level), 2)]
        tree.append(level)
    return tree                                       # tree[-1][0] is the root

def diff(a, b, level=None, index=0, compared=None):
    """Return indexes of differing leaf blocks, descending only into differing subtrees."""
    compared = compared if compared is not None else [0]
    level = len(a) - 1 if level is None else level
    compared[0] += 1
    if a[level][index] == b[level][index]:
        return []
    if level == 0:
        return [index]
    out = []
    for child in (2 * index, 2 * index + 1):
        if child < len(a[level - 1]):
            out += diff(a, b, level - 1, child, compared)
    return out

blocks = [f"row-{i}".encode() for i in range(1024)]
replica = list(blocks)
replica[777] = b"row-777-changed"
ta, tb = build(blocks), build(replica)
counter = [0]
assert ta[-1][0] != tb[-1][0]
assert diff(ta, tb, compared=counter) == [777]
# ~2 × tree height comparisons, not 1024
assert counter[0] < 30
```

### Other structures worth naming

| Structure | What it does | Where you'll mention it |
|---|---|---|
| **Skip list** | Sorted linked list with "express lanes"; O(log n) search/insert; easy to make concurrent | Redis sorted sets, LSM memtables |
| **Trie** | Prefix tree | Autocomplete ([Autocomplete approaches](#autocomplete-approaches)), IP routing tables |
| **Consistent hash ring** | Key → node with minimal movement on changes | Sharding, cache clusters ([Consistent hashing in detail](databases.md#consistent-hashing-in-detail)) |
| **Ring buffer** | Fixed-size circular array | Sliding-window counters, recent-events logs |
| **Inverted index** | Term → documents | Search ([Inverted index](#inverted-index)) |
| **Min-heap** | Fast access to the smallest item | Schedulers (next job by time), top-K, merging sorted streams |
