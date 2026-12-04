# Advanced topics

Space-efficient structures, bit manipulation, math, string matching, range queries, advanced graphs and DP, ordered sets, randomized algorithms.

## Contents

- [Space-efficient structures at scale](#space-efficient-structures-at-scale)
  - [Bloom Filters](#bloom-filters)
  - [GeoHash](#geohash)
  - [Merkle Trees](#merkle-trees)
- [Bit manipulation](#bit-manipulation)
  - [Operators and the tricks built on them](#operators-and-the-tricks-built-on-them)
  - [Masks as sets: enumerating subsets](#masks-as-sets-enumerating-subsets)
  - [Python-specific gotchas](#python-specific-gotchas)
  - [Problems](#problems)
- [Math for coding interviews](#math-for-coding-interviews)
  - [GCD, LCM and fast exponentiation](#gcd-lcm-and-fast-exponentiation)
  - [Modular arithmetic and counting](#modular-arithmetic-and-counting)
  - [Primes: sieve and factorisation](#primes-sieve-and-factorisation)
  - [Problems](#problems-1)
- [String matching: KMP, Z-function, Manacher](#string-matching-kmp-z-function-manacher)
  - [Why naive matching is slow, and the KMP idea](#why-naive-matching-is-slow-and-the-kmp-idea)
  - [Z-function](#z-function)
  - [Manacher's algorithm (longest palindrome in O(n))](#manachers-algorithm-longest-palindrome-in-on)
  - [Problems](#problems-2)
- [Range queries: Fenwick tree, segment tree, sparse table](#range-queries-fenwick-tree-segment-tree-sparse-table)
  - [Choosing a structure](#choosing-a-structure)
  - [Fenwick tree (binary indexed tree)](#fenwick-tree-binary-indexed-tree)
  - [Segment tree, with lazy propagation](#segment-tree-with-lazy-propagation)
  - [Sparse table: O(1) range minimum on a static array](#sparse-table-o1-range-minimum-on-a-static-array)
- [Advanced graph algorithms](#advanced-graph-algorithms)
  - [0-1 BFS](#0-1-bfs)
  - [A* search](#a-search)
  - [Euler paths: use every edge exactly once](#euler-paths-use-every-edge-exactly-once)
  - [LCA with binary lifting](#lca-with-binary-lifting)
  - [Maximum flow (know the idea)](#maximum-flow-know-the-idea)
- [Advanced dynamic programming](#advanced-dynamic-programming)
  - [Digit DP](#digit-dp)
  - [Monotonic-deque optimisation](#monotonic-deque-optimisation)
  - [Meet in the middle](#meet-in-the-middle)
  - [DP over a DAG and memoized DFS](#dp-over-a-dag-and-memoized-dfs)
- [Ordered sets, balanced BSTs and skip lists](#ordered-sets-balanced-bsts-and-skip-lists)
  - [Why you sometimes need an ordered set](#why-you-sometimes-need-an-ordered-set)
  - [Python workarounds](#python-workarounds)
  - [A skip list from scratch](#a-skip-list-from-scratch)
- [Randomized and streaming algorithms](#randomized-and-streaming-algorithms)
  - [Shuffling and weighted picks](#shuffling-and-weighted-picks)
  - [Reservoir sampling](#reservoir-sampling)
  - [Majority vote and O(1)-random sets](#majority-vote-and-o1-random-sets)

---

## Space-efficient structures at scale

Data structures that trade exactness or strict ordering for space/time efficiency at scale — used as cheap first checks or approximations in front of expensive operations.

The same structures appear from the system-design side in the HLD guide's [special data structures chapter](../Design/caching-and-search.md#special-data-structures).

### Bloom Filters

Bloom filters are compact filters that answer "definitely not present" or "probably present."

Used correctly, they have false positives but no false negatives for items that were added. Sizing matters: choose the expected item count and false-positive rate up front, then derive the bit-array size and number of hash functions.


#### How it works


- A bit array of size `m`, all initialized to 0, plus `k` independent hash functions.
- **Add**: hash the item with all `k` functions, set the resulting `k` bit positions to 1.
- **Check**: hash the item with all `k` functions — if *any* of those bits is 0, the item was definitely never added; if all are 1, it's probably present (could be a false positive from bit overlap with other items).

```
add("apple")  → hash1=2, hash2=5, hash3=9  → set bits 2,5,9
check("apple")→ bits 2,5,9 all 1           → "probably present" ✓
check("pear") → hash1=2, hash2=7, hash3=9  → bit 7 is 0          → "definitely not present"
```

![Bloom filter bit array — add and check](../images/bloom-filter-mechanics.svg)


#### Sizing


Pick `n` (expected item count) and `p` (acceptable false-positive rate) upfront, then derive:

```
m = -(n * ln(p)) / (ln 2)^2      # bits needed
k = (m / n) * ln(2)              # optimal number of hash functions
```

Undersizing `m` for the actual `n` inserted is the most common mistake — as the filter fills up, the false-positive rate climbs well past the target `p`.


#### Simple Implementation (Python)


Only needs a bit array and hash functions. Instead of running `k` independent hash functions, this uses **double hashing** (Kirsch-Mitzenmacher) — derive `k` positions from just two hashes (`h1`, `h2`) via `h1 + i*h2`, which is cheaper and works just as well in practice.

⚠️ **Never hash with a language's default/built-in hash function** (Python's `hash()`, etc.) if the filter is saved to disk, shared between services, or reused after a restart. `hash()` on `str`/`bytes` is randomized per-process (`PYTHONHASHSEED`) as a DoS mitigation — the same item hashes to different bit positions in a different process, so loading a persisted filter elsewhere silently corrupts lookups (including false negatives, which breaks the core guarantee). Use a fixed, deterministic hash — `hashlib` here, or MurmurHash/xxHash in production — so the same item always maps to the same bits everywhere.

```python
import math
import hashlib


class BloomFilter:
    def __init__(self, n: int, p: float):
        """n = expected item count, p = target false-positive rate."""
        self.m = self._bit_array_size(n, p)
        self.k = self._hash_count(self.m, n)
        self.bits = bytearray(math.ceil(self.m / 8))  # m bits, packed into bytes

    @staticmethod
    def _bit_array_size(n: int, p: float) -> int:
        return math.ceil(-(n * math.log(p)) / (math.log(2) ** 2))

    @staticmethod
    def _hash_count(m: int, n: int) -> int:
        return max(1, round((m / n) * math.log(2)))

    def _hashes(self, item: str) -> list[int]:
        """Derive k bit positions from two base hashes (double hashing)."""
        h1 = int(hashlib.md5(item.encode()).hexdigest(), 16)
        h2 = int(hashlib.sha1(item.encode()).hexdigest(), 16)
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def _set_bit(self, pos: int) -> None:
        self.bits[pos // 8] |= 1 << (pos % 8)

    def _get_bit(self, pos: int) -> bool:
        return bool(self.bits[pos // 8] & (1 << (pos % 8)))

    def add(self, item: str) -> None:
        for pos in self._hashes(item):
            self._set_bit(pos)

    def check(self, item: str) -> bool:
        """False -> definitely not present. True -> probably present."""
        return all(self._get_bit(pos) for pos in self._hashes(item))


# ── Usage ────────────────────────────────────────────────────
bf = BloomFilter(n=1000, p=0.01)

bf.add("apple")
bf.add("banana")

print(bf.check("apple"))   # True  — probably present
print(bf.check("pear"))    # False — definitely not present
print(bf.m, bf.k)          # e.g. 9586 bits, 7 hash functions
```

Not production-grade (`md5`/`sha1` are slower than purpose-built hashes like MurmurHash, and there's no serialization), but it shows the mechanics end to end. For real use, reach for a library — `pybloom-live` (Python), Guava's `BloomFilter` (Java), or RedisBloom (`BF.ADD`/`BF.EXISTS`).


#### Pros


- O(k) constant-time add/lookup, independent of item count.
- Very space-efficient — stores bits, not the actual keys.
- No false negatives — safe to skip an expensive lookup whenever the filter says "not present."


#### Cons


- False positives are inherent — must size for an acceptable rate.
- No deletion in the standard version — clearing a bit can silently break membership for other items that hash to it.
- Can't enumerate or retrieve items — membership test only.
- Not suitable where exact answers matter (legal, security, financial decisions).


#### Where it's used


- **Databases** — LSM-tree engines (RocksDB, Cassandra, HBase) keep a bloom filter per SSTable to skip disk reads for keys that don't exist.
- **Caches** — check the filter before hitting cache/DB to avoid cache penetration from repeated lookups of nonexistent keys.
- **Crawlers** — dedupe visited URLs without storing the full URL set.
- **Distributed systems** — reduce cross-node calls, e.g., a node checks its bloom filter before asking a peer "do you have this key?"


#### Real-world examples


| Application                       | How it uses a Bloom filter                                                                                                          |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| **Google Chrome** (Safe Browsing) | Originally kept a local Bloom filter of malicious-URL hash prefixes and only asked Google on a hit. It later moved to a compact sorted prefix set and now also does real-time hash-prefix lookups, so treat it as a historical example of the "cheap local check first" pattern. |
| **Apache Cassandra**              | Each SSTable has a bloom filter of its row keys — skips a disk read entirely if the filter says the key isn't in that SSTable.       |
| **Apache HBase**                  | Same idea per `StoreFile` — avoids opening files that can't contain the requested row/column.                                       |
| **RocksDB / LevelDB**             | Per-SST-file filter block, checked before a disk seek — the backbone of the "skip the read" pattern used above by Cassandra/HBase.  |
| **Bitcoin (BIP 37, SPV wallets — legacy)** | Lightweight wallets sent a bloom filter of their addresses to a full node, which replied only with matching transactions. Privacy turned out weaker than intended (the filters leak addresses), and it's been largely replaced by BIP 157/158 compact block filters: the node sends a per-block filter and the wallet checks it locally. |
| **Ethereum**                      | Every block header carries a bloom filter over event-log topics — light clients check it to decide if a block is even worth downloading for logs matching a query. |
| **Akamai CDN**                    | Uses a bloom filter to detect "one-hit-wonders" (objects requested only once) so they're not cached, avoiding cache pollution.       |
| **Medium**                        | Used a bloom filter to avoid re-recommending articles a user has already read/seen, without storing full read-history per user.     |
| **Squid proxy**                   | Cache digests (bloom-filter-based summaries) let proxies ask peers "do you have this object?" without a full protocol round trip.    |
| **Redis (RedisBloom module)**     | Ships probabilistic data structures — `BF.ADD` / `BF.EXISTS` — as a first-class Redis command, for app-level use without hand-rolling one. |
| **PostgreSQL (`bloom` extension)**| A contrib index type using a bloom filter per row for fast equality checks across many columns at once, when no single column is selective enough for a B-tree. |


#### Scaling it


A single fixed-size filter degrades as item count grows past its sized `n` — fill ratio rises and so does the false-positive rate. Options:

- **Scalable Bloom Filter** — chain multiple filters; when one fills up, add a new one (typically with a tighter `p`), and check membership across the whole chain (OR across filters). Avoids a full rebuild.
- **Counting Bloom Filter** — replace each bit with a small counter (e.g., 4 bits) so deletion becomes decrementing instead of clearing a shared bit. Costs more memory for the ability to delete.
- **Shard by key** — in distributed systems, give each shard/node its own filter sized for its slice of the keyspace, rather than one giant shared filter.
- **Periodic rebuild** — once actual `n` outgrows the original estimate by a wide margin, recompute `m`/`k` and re-insert all known items rather than letting `p` silently drift.

![Bloom filter scaling — chained filters vs sharding by key](../images/bloom-filter-scaling.svg)

**Default advice:** size generously for expected growth up front — resizing/rebuilding a bloom filter isn't a cheap in-place operation like resizing a hash table, since bit positions depend on `m`.

### GeoHash

Location systems keep needing to answer one question fast: *what's near this point?* Scanning every lat/lng row and computing distance one by one doesn't work once there are millions of restaurants, drivers, or devices.

Geohash turns a location into a short string, where nearby places usually share a prefix. That lets an ordinary ordered index (a B-tree) fetch a small set of candidates before doing any real distance math.

Geohash is not an exact distance calculator — it's a first-pass filter. Real systems still check neighboring cells, compute actual distance, and pick precision deliberately.


#### How it works


Three steps: repeatedly halve the longitude and latitude ranges, interleave the resulting bits (longitude first), then base32-encode every 5 bits.

**Splitting the range** — at each step, ask "is the target in the lower or upper half of the current range?" `0` for lower, `1` for upper, then recurse into that half.

Encoding `(19.0760, 72.8777)` — Mumbai:

| # | Longitude range | Mid | Value vs mid | Bit |
|---|---|---|---|---|
| 1 | [-180, 180] | 0 | ≥ | 1 |
| 2 | [0, 180] | 90 | < | 0 |
| 3 | [0, 90] | 45 | ≥ | 1 |
| 4 | [45, 90] | 67.5 | ≥ | 1 |
| 5 | [67.5, 90] | 78.75 | < | 0 |

| # | Latitude range | Mid | Value vs mid | Bit |
|---|---|---|---|---|
| 1 | [-90, 90] | 0 | ≥ | 1 |
| 2 | [0, 90] | 45 | < | 0 |
| 3 | [0, 45] | 22.5 | < | 0 |
| 4 | [0, 22.5] | 11.25 | ≥ | 1 |
| 5 | [11.25, 22.5] | 16.875 | ≥ | 1 |

**Interleave** (longitude bit, latitude bit, repeat): `1 1 0 0 1 0 1 1 0 1` → grouped into 5-bit chunks → `11001` (=25) and `01101` (=13).

**Base32-encode** each chunk with the geohash alphabet `0123456789bcdefghjkmnpqrstuvwxyz` (`a`, `i`, `l`, `o` skipped to avoid misreads) → index 25 = `t`, index 13 = `e` → geohash starts `"te…"`, and continues to `"te7ud2ev"` at 8 characters.

![Geohash encoding — split range, interleave bits, base32 encode](../images/geohash-encoding.svg)

Same input always produces the same string — that's what makes a geohash usable as a plain, sortable index key.

Points sharing a prefix are in the same rectangular cell; longer shared prefixes mean closer points. But the reverse isn't guaranteed — two nearby points can fall on opposite sides of a cell boundary and get completely different prefixes (see the boundary problem below).


#### Precision


Precision is just string length — each extra character adds 5 bits, so the cell shrinks fast. Approximate cell size **near the equator**:

| Length | Cell width | Cell height | Typical use |
|---|---|---|---|
| 4 | 39.1 km | 19.5 km | City-level grouping |
| 5 | 4.9 km | 4.9 km | Neighborhood search |
| 6 | 1.2 km | 0.61 km | Nearby candidates |
| 7 | 153 m | 153 m | Block-level candidates |
| 8 | 38 m | 19 m | Building-level candidates |
| 9 | 4.8 m | 4.8 m | Fine outdoor positioning |

Cell height stays fairly constant; cell **width shrinks toward the poles** because longitude lines converge — a 6-char cell in San Francisco (~38°N) is narrower east-west than the same cell at the equator.

Rule of thumb: 5 chars for broad discovery ("restaurants nearby"), 6–7 for nearby drivers/couriers/stores, 8+ only when GPS accuracy and data density justify it. Don't guess — measure candidate counts in dense areas (Manhattan) and sparse ones (rural) separately; they behave very differently at the same precision.


#### Nearby search


1. Convert the query point to a geohash at the chosen precision.
2. Fetch candidates via a prefix query (`LIKE '9q8yy%'`, or the equivalent range scan `WHERE geohash >= '9q8yy' AND geohash < '9q8yz'`).
3. **Also query the 8 neighboring cells** — a point 10m from the query center can sit just across a cell boundary and get skipped by a single-prefix query. This is the most common geohash bug: works in a demo, silently drops edge results in production.
4. Apply an exact distance filter (haversine) on the combined candidate set — the grid gives rectangles, the real search area is a circle, so corners bring in extra false candidates that must be filtered out.
5. Rank and page (ETA, availability, price, relevance — business logic, not geohash's job).

![Geohash nesting and the 9-cell neighbor query](../images/geohash-neighbors.svg)


#### Simple Implementation (Python)


```python
import math

BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"
BASE32_INDEX = {c: i for i, c in enumerate(BASE32)}


def encode(lat: float, lon: float, precision: int = 8) -> str:
    lat_range, lon_range = [-90.0, 90.0], [-180.0, 180.0]
    geohash, bit, ch, even = [], 0, 0, True  # longitude bit goes first

    while len(geohash) < precision:
        rng = lon_range if even else lat_range
        val = lon if even else lat
        mid = (rng[0] + rng[1]) / 2
        if val >= mid:
            ch, rng[0] = (ch << 1) | 1, mid
        else:
            ch, rng[1] = ch << 1, mid
        even, bit = not even, bit + 1
        if bit == 5:
            geohash.append(BASE32[ch])
            bit = ch = 0

    return "".join(geohash)


def decode(geohash: str) -> tuple[float, float, float, float]:
    """Returns (lat, lon, lat_error, lon_error) — error is the half-height/width of the cell."""
    lat_range, lon_range, even = [-90.0, 90.0], [-180.0, 180.0], True

    for char in geohash:
        for shift in (4, 3, 2, 1, 0):
            bit = (BASE32_INDEX[char] >> shift) & 1
            rng = lon_range if even else lat_range
            mid = (rng[0] + rng[1]) / 2
            rng[0 if bit else 1] = mid
            even = not even

    lat = (lat_range[0] + lat_range[1]) / 2
    lon = (lon_range[0] + lon_range[1]) / 2
    return lat, lon, (lat_range[1] - lat_range[0]) / 2, (lon_range[1] - lon_range[0]) / 2


def neighbors(geohash: str) -> dict[str, str]:
    """Approximate the 8 surrounding cells by nudging one cell-width/height in each direction."""
    lat, lon, lat_err, lon_err = decode(geohash)
    deltas = {"n": (1, 0), "s": (-1, 0), "e": (0, 1), "w": (0, -1),
              "ne": (1, 1), "nw": (1, -1), "se": (-1, 1), "sw": (-1, -1)}
    return {
        name: encode(lat + dlat * 2 * lat_err, lon + dlon * 2 * lon_err, len(geohash))
        for name, (dlat, dlon) in deltas.items()
    }


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dlmb = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# ── Usage ────────────────────────────────────────────────────
gh = encode(19.0760, 72.8777, precision=8)
print(gh)                              # te7ud2ev
print(decode(gh))                      # (19.0759..., 72.8776..., ~8.6e-05, ~1.7e-04)
print(neighbors(gh))                   # {'n': 'te7ud2ey', 's': 'te7ud2eu', ...}
print(haversine_km(19.0760, 72.8777, *decode(gh)[:2]))  # ~0.008 km round-trip error
```

Verified: `encode(19.0760, 72.8777, 2)` → `"te"`, matching the hand trace above, and `decode("ezs42")` reproduces the well-known geohash.org example (~42.605, -5.603).

Not production-grade — no Date Line/pole handling, and the neighbor function approximates via re-encoding rather than direct bit manipulation. For real use: `python-geohash`, `pygeohash`, or a database's native geo type.


#### Pros


- Plain string — sorts, indexes (B-tree), and stores in any normal column, no special database feature required.
- Prefix search doubles as coarse-to-fine spatial search: shorter prefix = wider area, longer = narrower.
- Cheap to compute and compare — good as a sharding or cache key, not just a query filter.


#### Cons


- **Boundary problem** — nearby points can land in different cells (and totally different prefixes) if they straddle a cell edge. Always the top source of "missing nearby results" bugs.
- **Rectangular cells, not circles** — a radius search over a grid always pulls in extra corner candidates that need filtering.
- **Uneven cell size** — longitude degrees shrink toward the poles, so the same precision means a narrower cell at higher latitudes.
- **Date Line / poles** — points at ±180° longitude are physically adjacent but can have very different prefixes; very high latitudes behave poorly since longitude lines converge.
- Not a distance function — always needs a second, exact pass (haversine or the DB's distance function) before showing results to a user.


#### Where it's used


| Application | How it uses Geohash |
|---|---|
| **Redis** (`GEOADD`/`GEOSEARCH`) | Stores each member in a sorted set using a 52-bit interleaved geohash-style score — geo commands are a thin layer over that ordering. |
| **Elasticsearch** | `geohash_grid` aggregation buckets documents by geohash prefix for map heatmaps and tile rendering. |
| **MongoDB** (legacy `2d` index) | Pre-`2dsphere` index type built on a geohash-like space-filling curve; `2dsphere` has since replaced it for most new code. |
| **Firebase / GeoFire** | Stores a geohash string alongside lat/lng in Firestore/Realtime DB so "nearby" queries can run as plain range queries — no native geo index needed. |
| **Uber** (early marketplace) | Used geohash-based cells for driver/rider matching and surge pricing regions before moving to H3 for better neighbor uniformity. |
| **BigQuery / Snowflake** | Expose a `ST_GEOHASH`/`GEOHASH` SQL function for bucketing rows into cells directly in analytics queries. |


#### Scaling it


- **Store raw coordinates separately** — the geohash is an index key, not the source of truth. Keep `lat`/`lon` columns for exact distance checks, map display, and rebuilding the geohash if precision changes.
- **Combine with business filters** — real queries filter by status, category, or tenant too (`WHERE geohash LIKE '9q8yy%' AND status = 'open'`). Index/partition to match the actual query shape, not location alone.
- **Moving objects need a different store** — don't update a relational row on every GPS ping. Put live location (drivers, couriers, devices) in Redis/DynamoDB/Cassandra with TTLs or heartbeats, and keep it separate from historical location events.
- **Hot cells** — a busy downtown cell can dwarf the read/write volume of many rural cells combined. Shard by region-plus-load, cache heavy cells, and keep live-location writes off the slow path.
- **Reach for a native geo index first** — PostGIS (GiST/SP-GiST), MongoDB `2dsphere`, Elasticsearch `geo_point`/`geo_shape`, or Redis `GEO*` all handle the boundary/pole/Date-Line edge cases properly. Geohash is still worth it as a simple sharding/cache key even when a real spatial index handles the actual queries.
- **H3 (hexagonal) or S2 (spherical)** are the usual next step when neighbor uniformity, polygon covering, or global edge cases (Date Line, poles) start to matter more than a simple string key.

### Merkle Trees

To check whether a large file or dataset arrived correctly, you could compare one checksum for the whole thing. That works when it matches — but when it doesn't, all it tells you is "something changed." It doesn't say *what*, so the system may have to re-fetch or re-compare everything.

A Merkle tree fixes that by hashing data in chunks: hash each block, hash those hashes in pairs, keep going until one root hash remains. The root tells you if anything changed at all; the tree beneath it tells you exactly which block.


#### How it works


- **Leaves** — hash of each individual data block.
- **Parents** — hash of the concatenation of their two children's hashes.
- **Root** — one hash that commits to the entire dataset.
- **Odd number of blocks** — duplicate the last hash so it has a pairing partner; keeps the tree shape simple.

```
Root = H(H12 + H34)
H12  = H(H1 + H2)          H34  = H(H3 + H4)
H1 = H(Block1)  H2 = H(Block2)   H3 = H(Block3)  H4 = H(Block4)
```

Change Block 3, and only the hashes on its path to the root recompute — `H3 → H34 → Root`. `H1`, `H2`, and `H12` are untouched, because they never depended on Block 3.

![Merkle tree — a single block change cascades to the root along one path](../images/merkle-tree-structure.svg)


#### Two things it enables


**Merkle proof — verify one block cheaply.** To prove Block 3 is correct against a trusted root, you don't need the whole tree — just the sibling hashes along its path (here, `H4` and `H12`): recompute `H3 = H(Block3)`, then `H34 = H(H3+H4)`, then `Root = H(H12+H34)`, and compare to the trusted root. `log₂(n)` hashes instead of `n`.

**Tree diff — find what differs between two copies.** Two nodes holding the same data range compare root hashes first. Match → done, no further work. Differ → compare children; whichever child hash matches gets skipped entirely, whichever differs gets walked into recursively — repeat until you land on the actual mismatched block(s). Finding one bad block among ~1M takes ~20 comparisons, not a million.

![Merkle proof and tree-diff sync](../images/merkle-proof-sync.svg)


#### Simple Implementation (Python)


```python
import hashlib


class MerkleTree:
    def __init__(self, data_blocks):
        self.leaves = [self._hash(block) for block in data_blocks]
        self.tree = self._build_tree(self.leaves)

    def _hash(self, data):
        if isinstance(data, str):
            data = data.encode()
        return hashlib.sha256(data).hexdigest()

    def _build_tree(self, leaves):
        if not leaves:
            return []
        tree = [leaves]
        current_level = leaves
        while len(current_level) > 1:
            next_level = []
            for i in range(0, len(current_level), 2):
                left = current_level[i]
                right = current_level[i + 1] if i + 1 < len(current_level) else left  # duplicate odd tail
                next_level.append(self._hash(left + right))
            tree.append(next_level)
            current_level = next_level
        return tree

    def get_root(self):
        return self.tree[-1][0] if self.tree else None

    def get_proof(self, index):
        """Sibling hashes needed to verify the leaf at `index`."""
        if index >= len(self.leaves):
            raise IndexError("Index out of range")
        proof = []
        current_index = index
        for level in self.tree[:-1]:  # exclude root level
            if current_index % 2 == 0:
                sibling_index, direction = current_index + 1, "right"
            else:
                sibling_index, direction = current_index - 1, "left"
            sibling_hash = level[sibling_index] if sibling_index < len(level) else level[current_index]
            proof.append((direction, sibling_hash))
            current_index //= 2
        return proof

    def verify_proof(self, data, proof, root):
        current_hash = self._hash(data)
        for direction, sibling_hash in proof:
            current_hash = self._hash(sibling_hash + current_hash) if direction == "left" \
                else self._hash(current_hash + sibling_hash)
        return current_hash == root


# ── Usage ────────────────────────────────────────────────────
transactions = ["tx1: Alice->Bob $50", "tx2: Bob->Carol $30", "tx3: Carol->Dave $20", "tx4: Dave->Eve $10"]
tree = MerkleTree(transactions)
root = tree.get_root()

proof = tree.get_proof(2)                                  # only 2 sibling hashes for 4 leaves
print(tree.verify_proof(transactions[2], proof, root))     # True
print(tree.verify_proof("tx3: Carol->Dave $999", proof, root))  # False — tampered data fails
```

Verified against the odd-leaf case too (5 blocks → last one duplicated) — every leaf's proof still round-trips correctly.


#### Pros


- Verify one item in O(log n) instead of O(n) — a small proof, not the whole dataset.
- Detect *and* localize changes — a plain checksum only tells you "different," a Merkle tree tells you "block 3 is different."
- Comparing two trees skips every matching branch — sync work is proportional to what actually changed, not total data size.


#### Cons


- Doesn't prevent tampering by itself — it only detects it, and only if you already have a trusted root from somewhere else (out-of-band, or signed).
- **Second-preimage / node-confusion attack** on naive implementations: if a leaf hash `H(block)` and an internal-node hash `H(left+right)` live in the same hash space, an attacker can craft a leaf whose content equals some `left+right` pair and pass it off as an internal node (or vice versa), forging a valid-looking proof for data that was never in the tree. The standard fix (RFC 6962 / Certificate Transparency) is **domain separation** — prefix leaf hashes with `0x00` and internal-node hashes with `0x01` before hashing, so the two can never collide. The reference implementation above skips this for clarity — don't skip it in anything real.
- Tree must be rebuilt (or incrementally updated) whenever blocks change — costly for highly mutable data. Append-only logs avoid full rebuilds by shaping the tree so an append only touches O(log n) nodes. Certificate Transparency's RFC 6962 tree does this, and some blockchains use a **Merkle Mountain Range** (a forest of perfect binary trees) for the same goal.
- Not a membership/lookup structure like a Bloom filter — it verifies data you already have a block index for, it doesn't answer "is X in this set" cheaply on its own.


#### Where it's used


| Application | How it uses a Merkle tree |
|---|---|
| **Git** | Commit hashes depend on a tree of file/directory hashes plus the parent commit hash — changing any historical file changes every hash after it, which is how Git detects corruption or history tampering. |
| **Bitcoin** | Each block header stores the Merkle root of its transaction list — light (SPV) clients verify a transaction is in a block via a small proof, without downloading every transaction. |
| **Ethereum** | Goes further with a **Merkle Patricia Trie** — a Merkle tree merged with a prefix trie — for state, storage, and receipts. This is a common interview gotcha: it's not the same plain binary tree Bitcoin uses for its tx list; the trie structure also gives efficient key-based lookups and proofs-of-absence, not just proofs-of-inclusion. |
| **Cassandra / DynamoDB-style stores** | Each replica builds a Merkle tree over its data range; nodes exchange roots and walk down only the mismatched branches to repair drift (anti-entropy repair; read repair is a separate per-read mechanism that doesn't use Merkle trees). |
| **Certificate Transparency logs** | Append-only Merkle hash tree (RFC 6962) of issued TLS certificates, with O(log n) inclusion and consistency proofs — lets auditors verify a certificate was logged and catch mis-issued ones without trusting the log operator blindly. |
| **IPFS / content-addressed storage** | Files are chunked and hashed into a Merkle DAG — identical chunks across different files are naturally deduplicated and independently verifiable. |


#### Merkle tree vs. hash list vs. Bloom filter


| | Hash list | Merkle tree | Bloom filter |
|---|---|---|---|
| Verify one item | O(n) | O(log n) | O(k) |
| Detect changed data | Yes | Yes | No |
| Find *what* changed | O(n) | O(log n) | N/A |
| Space | O(n) | O(n) | O(n) bits (~9.6 bits/item at 1% FP), independent of key size |
| Best for | simple whole-file checks | data sync, proofs, tamper detection | fast membership checks |

Reach for a Merkle tree when you need both "did anything change?" and "which part?" — a checksum alone only answers the first, a Bloom filter answers neither (it answers "have I seen this item," a different question).


## Bit manipulation


### Operators and the tricks built on them

An integer is a row of bits, and bitwise operators work on all of them at once.

| Operation | Code | Example (x = 12 = `1100`) |
|---|---|---|
| Is bit i set? | `(x >> i) & 1` | bit 2 → 1 |
| Set bit i | `x \| (1 << i)` | i = 0 → `1101` (13) |
| Clear bit i | `x & ~(1 << i)` | i = 3 → `0100` (4) |
| Toggle bit i | `x ^ (1 << i)` | i = 1 → `1110` (14) |
| Drop the lowest set bit | `x & (x - 1)` | `1000` (8) |
| Keep only the lowest set bit | `x & -x` | `0100` (4) |
| Power of two? | `x > 0 and x & (x - 1) == 0` | 12 → False |
| Count set bits | `x.bit_count()` (3.10+) or `bin(x).count("1")` | 2 |
| Number of bits needed | `x.bit_length()` | 4 |

**Why `x & (x - 1)` works:** subtracting 1 flips the lowest set bit to 0 and every bit below it to 1; AND-ing with the original clears exactly that lowest set bit. Repeating it counts set bits in O(number of set bits) — Kernighan's trick.

**XOR is the star of bit problems** because `a ^ a = 0`, `a ^ 0 = a`, and order doesn't matter. XOR-ing a whole list cancels every value that appears twice.

```python
from functools import reduce
from operator import xor

def single_number(nums: list[int]) -> int:
    """Every value appears twice except one."""
    return reduce(xor, nums, 0)

def missing_number(nums: list[int]) -> int:
    """nums has n distinct values from 0..n with one missing: XOR indices and values together."""
    return reduce(xor, range(len(nums) + 1), 0) ^ reduce(xor, nums, 0)

def count_bits_upto(n: int) -> list[int]:
    """bits[i] = bits[i >> 1] + lowest bit — a one-line DP."""
    bits = [0] * (n + 1)
    for i in range(1, n + 1):
        bits[i] = bits[i >> 1] + (i & 1)
    return bits

def kernighan(x: int) -> int:
    count = 0
    while x:
        x &= x - 1
        count += 1
    return count

assert single_number([4, 1, 2, 1, 2]) == 4
assert missing_number([3, 0, 1]) == 2
assert count_bits_upto(5) == [0, 1, 1, 2, 1, 2]
assert kernighan(0b1011_0000) == 3 == (0b1011_0000).bit_count()
```

### Masks as sets: enumerating subsets

With n ≤ 20 items, an integer mask of n bits represents a subset: bit i set means item i is in. That turns "all subsets" into a loop from 0 to 2ⁿ − 1, and is the basis of bitmask DP ([Bitmask & Probability DP](dp.md#bitmask--probability-dp)).

```python
def all_subsets(items: list) -> list[list]:
    n = len(items)
    return [[items[i] for i in range(n) if mask >> i & 1] for mask in range(1 << n)]

def submasks(mask: int) -> list[int]:
    """Every submask of `mask`, largest first — O(2^popcount) instead of O(2^n)."""
    out, sub = [], mask
    while True:
        out.append(sub)
        if sub == 0:
            return out
        sub = (sub - 1) & mask

assert sorted(map(tuple, all_subsets(["a", "b"]))) == [(), ("a",), ("a", "b"), ("b",)]
assert submasks(0b101) == [0b101, 0b100, 0b001, 0]
```

### Python-specific gotchas

- Python integers are **unbounded**: there's no overflow and no fixed 32-bit width, so `~5 == -6` and right-shifting a negative number keeps it negative forever. Problems written for 32-bit languages need an explicit mask.
- "Add two integers without `+`" (LeetCode 371) loops forever on negatives in Python unless you mask to 32 bits and convert back:

```python
def add_without_plus(a: int, b: int) -> int:
    MASK, MAX = 0xFFFFFFFF, 0x7FFFFFFF
    while b & MASK:
        a, b = (a ^ b) & MASK, ((a & b) << 1) & MASK   # sum without carry, carry
    a &= MASK
    return a if a <= MAX else ~(a ^ MASK)              # back to a signed Python int

assert add_without_plus(2, 3) == 5
assert add_without_plus(-7, 3) == -4
assert add_without_plus(-1, 1) == 0
```

**Maximum XOR of two numbers** is solved with a binary trie over the bits (greedily choose the opposite bit at each level) — see [Trie](linkedlist-trees-tries.md#trie).

### Problems

**To solve:**
- ⬜ [Single Number](https://leetcode.com/problems/single-number/) — XOR everything
- ⬜ [Number of 1 Bits](https://leetcode.com/problems/number-of-1-bits/) — `n &= n - 1` drops the lowest set bit
- ⬜ [Counting Bits](https://leetcode.com/problems/counting-bits/) — `bits[i] = bits[i >> 1] + (i & 1)`
- ⬜ [Reverse Bits](https://leetcode.com/problems/reverse-bits/) — reverse the 32 bits of an integer
- ⬜ [Missing Number](https://leetcode.com/problems/missing-number/) — XOR indices and values, or sum
- ⬜ [Sum of Two Integers](https://leetcode.com/problems/sum-of-two-integers/) — XOR is the sum, AND << 1 is the carry; mask to 32 bits in Python
- ⬜ [Minimum Flips to Make a OR b Equal to c](https://leetcode.com/problems/minimum-flips-to-make-a-or-b-equal-to-c/) — per bit: if c's bit is 1 and both are 0, one flip; if c's bit is 0, flip every 1 in a and b


## Math for coding interviews


### GCD, LCM and fast exponentiation

- **GCD** by Euclid: `gcd(a, b) = gcd(b, a % b)`, O(log min(a, b)). Python has `math.gcd` and `math.lcm`; know the algorithm anyway.
- **LCM** = a × b / gcd(a, b) — divide first to keep numbers small in fixed-width languages.
- **Fast power** (binary exponentiation): square the base and halve the exponent → O(log e) multiplications. Python's `pow(b, e, mod)` does it built in.

```python
def gcd(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return abs(a)

def fast_pow(base: int, exp: int, mod: int | None = None) -> int:
    result = 1
    while exp:
        if exp & 1:
            result = result * base if mod is None else result * base % mod
        base = base * base if mod is None else base * base % mod
        exp >>= 1
    return result

def my_pow(x: float, n: int) -> float:
    """LeetCode 50 — handles negative exponents."""
    if n < 0:
        x, n = 1 / x, -n
    result = 1.0
    while n:
        if n & 1:
            result *= x
        x *= x
        n >>= 1
    return result

assert gcd(84, 36) == 12 and 84 * 36 // gcd(84, 36) == 252
assert fast_pow(3, 200, 10**9 + 7) == pow(3, 200, 10**9 + 7)
assert abs(my_pow(2.0, -2) - 0.25) < 1e-12
```

### Modular arithmetic and counting

Answers that "may be large" are asked **modulo 10⁹ + 7** (a prime). The rules:
- `(a + b) % m`, `(a * b) % m` and `(a - b) % m` can be reduced at every step (Python's `%` is always non-negative for a positive m; in Java/C++ add m before taking `%` of a difference).
- **Division** needs a modular inverse. For a prime m, Fermat's little theorem gives `inverse(a) = a^(m−2) mod m`.
- **nCr mod p:** precompute factorials and inverse factorials once, then each query is O(1).

```python
MOD = 10**9 + 7

def make_ncr(limit: int):
    fact = [1] * (limit + 1)
    for i in range(1, limit + 1):
        fact[i] = fact[i - 1] * i % MOD
    inv = [1] * (limit + 1)
    inv[limit] = pow(fact[limit], MOD - 2, MOD)          # Fermat inverse
    for i in range(limit, 0, -1):
        inv[i - 1] = inv[i] * i % MOD
    return lambda n, r: 0 if r < 0 or r > n else fact[n] * inv[r] % MOD * inv[n - r] % MOD

ncr = make_ncr(1000)
assert ncr(5, 2) == 10 and ncr(10, 0) == 1 and ncr(3, 5) == 0
assert ncr(1000, 500) == __import__("math").comb(1000, 500) % MOD
assert ncr(18, 9) == 48620                       # lattice paths in a 10×10 grid (Unique Paths)
```

Counting identities that come up: paths in an m × n grid = C(m+n−2, m−1); **Catalan numbers** C(2n, n)/(n+1) count valid parenthesis strings, BST shapes with n nodes, and ways to triangulate a polygon; stars and bars: ways to put n identical balls into k boxes = C(n+k−1, k−1).

### Primes: sieve and factorisation

```python
def sieve(n: int) -> list[int]:
    """All primes ≤ n in O(n log log n): cross out multiples of each prime, starting at p²."""
    is_prime = bytearray([1]) * (n + 1)
    is_prime[0:2] = b"\x00\x00"
    for p in range(2, int(n ** 0.5) + 1):
        if is_prime[p]:
            is_prime[p * p::p] = bytearray(len(range(p * p, n + 1, p)))
    return [i for i in range(n + 1) if is_prime[i]]

def factorise(n: int) -> dict[int, int]:
    """Trial division up to √n — O(√n)."""
    factors, d = {}, 2
    while d * d <= n:
        while n % d == 0:
            factors[d] = factors.get(d, 0) + 1
            n //= d
        d += 1
    if n > 1:
        factors[n] = factors.get(n, 0) + 1
    return factors

assert sieve(30) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
assert len(sieve(10**6)) == 78498
assert factorise(360) == {2: 3, 3: 2, 5: 1}
```

**Other numeric habits:** use `math.isqrt(n)` instead of `int(n ** 0.5)` for big integers (floating-point square roots are off for large n); compare floats with a tolerance; for geometry, the **cross product** `(b−a) × (c−a)` tells you whether three points turn left, right, or are collinear, without any division.

### Problems

**To solve:**
- ⬜ [Greatest Common Divisor of Strings](https://leetcode.com/problems/greatest-common-divisor-of-strings/) — if `s + t == t + s`, the answer is the prefix of length gcd(len)

- ✅ **Unique Paths**: see [Pattern 8: Grid DP](dp.md#pattern-8-grid-dp) (combinatorics version: C(m+n-2, m-1))


## String matching: KMP, Z-function, Manacher


### Why naive matching is slow, and the KMP idea

Finding a pattern of length m in a text of length n by trying every start position is O(n·m) in the worst case (text `aaaa…ab`, pattern `aaab`): after a mismatch, the naive approach throws away everything it just learned.

**KMP** keeps that knowledge in a **prefix function** (also called the failure function or LPS array): `pi[i]` = length of the longest proper prefix of `pattern[:i+1]` that is also a suffix of it. On a mismatch, instead of restarting, jump the pattern pointer back to `pi[j−1]` — the longest part that's still known to match. Total time O(n + m).

```text
pattern = a b a b c
pi      = 0 0 1 2 0     ("abab" ends with "ab", which is also its prefix → 2)
```

```python
def prefix_function(s: str) -> list[int]:
    pi = [0] * len(s)
    k = 0
    for i in range(1, len(s)):
        while k and s[i] != s[k]:
            k = pi[k - 1]                 # fall back to the next-longest border
        if s[i] == s[k]:
            k += 1
        pi[i] = k
    return pi

def kmp_search(text: str, pattern: str) -> list[int]:
    """All start indices of pattern in text, O(n + m)."""
    if not pattern:
        return list(range(len(text) + 1))
    pi, out, k = prefix_function(pattern), [], 0
    for i, ch in enumerate(text):
        while k and ch != pattern[k]:
            k = pi[k - 1]
        if ch == pattern[k]:
            k += 1
        if k == len(pattern):
            out.append(i - k + 1)
            k = pi[k - 1]                 # keep going to find overlapping matches
    return out

assert prefix_function("ababc") == [0, 0, 1, 2, 0]
assert kmp_search("abababc", "abab") == [0, 2]
assert kmp_search("aaaa", "b") == []
# Shortest palindrome trick: the longest palindromic prefix of s is pi[-1] of s + "#" + reversed(s)
s = "aacecaaa"
assert prefix_function(s + "#" + s[::-1])[-1] == 7       # "aacecaa"
```

### Z-function

`z[i]` = length of the longest substring starting at i that matches a prefix of the string. Matching a pattern = compute Z on `pattern + "$" + text` and look for values equal to len(pattern). Same O(n + m) as KMP; some people find it easier to reason about.

```python
def z_function(s: str) -> list[int]:
    n = len(s)
    z, left, right = [0] * n, 0, 0
    for i in range(1, n):
        if i < right:
            z[i] = min(right - i, z[i - left])           # reuse the box [left, right)
        while i + z[i] < n and s[z[i]] == s[i + z[i]]:
            z[i] += 1
        if i + z[i] > right:
            left, right = i, i + z[i]
    return z

def z_search(text: str, pattern: str) -> list[int]:
    z, m = z_function(pattern + "\x00" + text), len(pattern)
    return [i - m - 1 for i in range(m + 1, len(z)) if z[i] >= m]

assert z_function("aabxaab") == [0, 1, 0, 0, 3, 1, 0]
assert z_search("abababc", "abab") == [0, 2]          # same answer as KMP
```

### Manacher's algorithm (longest palindrome in O(n))

Expanding around every centre is O(n²) and is the expected answer for [Longest Palindromic Substring](https://leetcode.com/problems/longest-palindromic-substring/). Manacher reaches O(n) by reusing the mirror image of palindromes already found, like the Z-function's box. It's rarely required; know that it exists and what it reuses.

```python
def longest_palindrome(s: str) -> str:
    t = "^#" + "#".join(s) + "#$"        # sentinels + separators: odd and even cases become one
    p, centre, right = [0] * len(t), 0, 0
    for i in range(1, len(t) - 1):
        if i < right:
            p[i] = min(right - i, p[2 * centre - i])     # mirror around the current centre
        while t[i + p[i] + 1] == t[i - p[i] - 1]:
            p[i] += 1
        if i + p[i] > right:
            centre, right = i, i + p[i]
    length, i = max((v, i) for i, v in enumerate(p))
    start = (i - length) // 2
    return s[start:start + length]

assert longest_palindrome("babad") in ("bab", "aba")
assert longest_palindrome("cbbd") == "bb"
assert longest_palindrome("forgeeksskeegfor") == "geeksskeeg"
```

**Which one?** Rolling hash ([Rolling hash (Rabin–Karp)](linear.md#rolling-hash-rabinkarp)) is the most flexible (compare any two substrings in O(1)) but probabilistic; KMP and Z are exact and linear. **Suffix arrays and suffix automata** answer harder queries (number of distinct substrings, longest repeated substring) and are almost never expected in interviews — name them if asked.

### Problems

- ✅ **Longest Palindromic Substring**: see [Two-pointer string tricks](linear.md#two-pointer-string-tricks) (Manacher makes it O(n))


## Range queries: Fenwick tree, segment tree, sparse table


### Choosing a structure

Prefix sums ([Pattern 1: Prefix Sums](linear.md#pattern-1-prefix-sums)) answer range-sum queries in O(1) — **as long as the array never changes**. One update forces an O(n) rebuild. When updates and queries are mixed, you need a tree:

| Structure | Update | Query | Supports | Use when |
|---|---|---|---|---|
| Prefix sums | O(n) | O(1) | Sums (invertible ops) | No updates |
| **Fenwick tree (BIT)** | O(log n) | O(log n) | Prefix sums / counts | Point updates + range sums; counting inversions |
| **Segment tree** | O(log n) | O(log n) | Any associative op: sum, min, max, gcd | Range min/max with updates; range updates with lazy propagation |
| **Sparse table** | — (static) | O(1) | Idempotent ops: min, max, gcd | Many range-min queries on a static array |

### Fenwick tree (binary indexed tree)

Each index i stores the sum of a block of elements ending at i, whose length is the lowest set bit of i (`i & -i`). A prefix query walks down by removing that bit; an update walks up by adding it — both touch O(log n) cells. About ten lines of code, which is why it's the interview favourite.

```python
class Fenwick:
    def __init__(self, n: int):
        self.tree = [0] * (n + 1)                     # 1-indexed

    def add(self, i: int, delta: int) -> None:        # a[i] += delta (i is 0-indexed)
        i += 1
        while i < len(self.tree):
            self.tree[i] += delta
            i += i & -i

    def prefix(self, i: int) -> int:                  # sum of a[0..i-1]
        total = 0
        while i:
            total += self.tree[i]
            i -= i & -i
        return total

    def range_sum(self, lo: int, hi: int) -> int:     # sum of a[lo..hi] inclusive
        return self.prefix(hi + 1) - self.prefix(lo)

def count_smaller_after_self(nums: list[int]) -> list[int]:
    """LeetCode 315: walk from the right; the BIT counts how many values seen so far are smaller."""
    ranks = {v: r for r, v in enumerate(sorted(set(nums)))}   # coordinate compression
    bit, out = Fenwick(len(ranks)), []
    for v in reversed(nums):
        out.append(bit.prefix(ranks[v]))                     # values with a smaller rank
        bit.add(ranks[v], 1)
    return out[::-1]

f = Fenwick(5)
for i, v in enumerate([5, 2, 7, 1, 3]):
    f.add(i, v)
assert f.range_sum(1, 3) == 10
f.add(2, -7)                                          # a[2] = 0
assert f.range_sum(0, 4) == 11
assert count_smaller_after_self([5, 2, 6, 1]) == [2, 1, 1, 0]
```

**Coordinate compression** (map values to their rank) is the usual companion: it lets a BIT index values up to 10⁹ using only as many cells as there are distinct values.

### Segment tree, with lazy propagation

A segment tree stores, for each node, the answer for a segment of the array; children split the segment in half. Any associative operation works. The iterative version below handles point updates and range-min queries; the recursive one adds **lazy propagation** for "add v to every element in [l, r]" in O(log n), by postponing updates to children until someone needs them.

```python
class MinSegTree:
    """Iterative, bottom-up: leaves at [n, 2n), parent of i is i // 2."""
    def __init__(self, data: list[int]):
        self.n = len(data)
        self.t = [0] * self.n + list(data)
        for i in range(self.n - 1, 0, -1):
            self.t[i] = min(self.t[2 * i], self.t[2 * i + 1])

    def update(self, i: int, value: int) -> None:
        i += self.n
        self.t[i] = value
        while i > 1:
            i //= 2
            self.t[i] = min(self.t[2 * i], self.t[2 * i + 1])

    def query(self, lo: int, hi: int) -> int:          # min over [lo, hi)
        res, lo, hi = float("inf"), lo + self.n, hi + self.n
        while lo < hi:
            if lo & 1:
                res, lo = min(res, self.t[lo]), lo + 1
            if hi & 1:
                hi -= 1
                res = min(res, self.t[hi])
            lo, hi = lo // 2, hi // 2
        return res

class LazySumTree:
    """Range add + range sum, recursive with lazy tags."""
    def __init__(self, n: int):
        self.n, self.sum, self.lazy = n, [0] * (4 * n), [0] * (4 * n)

    def _push(self, node: int, lo: int, hi: int) -> None:
        if self.lazy[node]:
            mid = (lo + hi) // 2
            for child, l, r in ((2 * node, lo, mid), (2 * node + 1, mid + 1, hi)):
                self.sum[child] += self.lazy[node] * (r - l + 1)
                self.lazy[child] += self.lazy[node]
            self.lazy[node] = 0

    def add(self, l: int, r: int, v: int, node: int = 1, lo: int = 0, hi: int | None = None) -> None:
        hi = self.n - 1 if hi is None else hi
        if r < lo or hi < l:
            return
        if l <= lo and hi <= r:                       # fully covered: tag it and stop
            self.sum[node] += v * (hi - lo + 1)
            self.lazy[node] += v
            return
        self._push(node, lo, hi)
        mid = (lo + hi) // 2
        self.add(l, r, v, 2 * node, lo, mid)
        self.add(l, r, v, 2 * node + 1, mid + 1, hi)
        self.sum[node] = self.sum[2 * node] + self.sum[2 * node + 1]

    def total(self, l: int, r: int, node: int = 1, lo: int = 0, hi: int | None = None) -> int:
        hi = self.n - 1 if hi is None else hi
        if r < lo or hi < l:
            return 0
        if l <= lo and hi <= r:
            return self.sum[node]
        self._push(node, lo, hi)
        mid = (lo + hi) // 2
        return self.total(l, r, 2 * node, lo, mid) + self.total(l, r, 2 * node + 1, mid + 1, hi)

st = MinSegTree([5, 2, 7, 1, 3])
assert st.query(0, 3) == 2 and st.query(2, 5) == 1
st.update(3, 9)
assert st.query(2, 5) == 3

lz, ref = LazySumTree(8), [0] * 8
for l, r, v in [(0, 3, 5), (2, 7, 1), (4, 4, 10)]:
    lz.add(l, r, v)
    for i in range(l, r + 1):
        ref[i] += v
assert all(lz.total(l, r) == sum(ref[l:r + 1]) for l in range(8) for r in range(l, 8))
```

### Sparse table: O(1) range minimum on a static array

Precompute `table[k][i]` = min of the 2ᵏ elements starting at i. Any range [l, r] is covered by two overlapping power-of-two blocks; because min is **idempotent** (overlap doesn't matter), the answer is the min of those two. O(n log n) build, O(1) query, no updates.

```python
def build_sparse(a: list[int]) -> list[list[int]]:
    table = [list(a)]
    k = 1
    while (1 << k) <= len(a):
        prev, half = table[-1], 1 << (k - 1)
        table.append([min(prev[i], prev[i + half]) for i in range(len(a) - (1 << k) + 1)])
        k += 1
    return table

def range_min(table: list[list[int]], l: int, r: int) -> int:
    k = (r - l + 1).bit_length() - 1
    return min(table[k][l], table[k][r - (1 << k) + 1])

a = [5, 2, 7, 1, 3, 8, 6]
sp = build_sparse(a)
assert all(range_min(sp, l, r) == min(a[l:r + 1]) for l in range(len(a)) for r in range(l, len(a)))
```


## Advanced graph algorithms


### 0-1 BFS

When edge weights are only 0 or 1 (e.g., "free to move along an arrow, cost 1 to change it"), Dijkstra works but a **deque** is simpler and O(V + E): push 0-weight neighbours to the **front** and 1-weight neighbours to the **back**. The deque always holds at most two distance values, so it stays sorted like Dijkstra's heap.

```python
from collections import deque

def min_cost_grid(grid: list[list[int]]) -> int:
    """LeetCode 1368: each cell points 1=right 2=left 3=down 4=up; changing a sign costs 1."""
    rows, cols = len(grid), len(grid[0])
    dirs = {1: (0, 1), 2: (0, -1), 3: (1, 0), 4: (-1, 0)}
    dist = [[float("inf")] * cols for _ in range(rows)]
    dist[0][0], dq = 0, deque([(0, 0)])
    while dq:
        r, c = dq.popleft()
        for sign, (dr, dc) in dirs.items():
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                w = 0 if grid[r][c] == sign else 1
                if dist[r][c] + w < dist[nr][nc]:
                    dist[nr][nc] = dist[r][c] + w
                    (dq.appendleft if w == 0 else dq.append)((nr, nc))
    return dist[-1][-1]

assert min_cost_grid([[1, 1, 1, 1], [2, 2, 2, 2], [1, 1, 1, 1], [2, 2, 2, 2]]) == 3
assert min_cost_grid([[1, 1, 3], [3, 2, 2], [1, 1, 4]]) == 0
```

### A* search

Dijkstra explores outward in every direction. **A\*** orders the frontier by `distance so far + h(node)`, where `h` is an **admissible** heuristic (never overestimates the remaining distance — e.g., Manhattan distance on a 4-direction grid). It finds the same shortest path while exploring far fewer nodes when the target is far away; with h = 0 it *is* Dijkstra. Used in games and maps; in interviews, mostly a follow-up to "can you make the grid search faster?".

```python
import heapq

def astar_grid(grid: list[str], start: tuple, goal: tuple) -> int:
    """Shortest path length on a grid of '.' and '#', 4 directions."""
    h = lambda p: abs(p[0] - goal[0]) + abs(p[1] - goal[1])
    best, heap = {start: 0}, [(h(start), 0, start)]
    while heap:
        _, g, (r, c) = heapq.heappop(heap)
        if (r, c) == goal:
            return g
        if g > best[(r, c)]:
            continue
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < len(grid) and 0 <= nc < len(grid[0]) and grid[nr][nc] == "." \
                    and g + 1 < best.get((nr, nc), float("inf")):
                best[(nr, nc)] = g + 1
                heapq.heappush(heap, (g + 1 + h((nr, nc)), g + 1, (nr, nc)))
    return -1

maze = ["....#",
        ".##.#",
        "...#.",
        "#...."]
assert astar_grid(maze, (0, 0), (3, 4)) == 7
assert astar_grid([".#", "#."], (0, 0), (1, 1)) == -1
```

### Euler paths: use every edge exactly once

A path that uses **every edge** once exists in a directed graph when all nodes with edges are connected (ignoring direction), at most one node has out-degree − in-degree = 1 (the start), at most one has −1 (the end), and the rest are balanced. **Hierholzer's algorithm** builds it in O(E): walk unused edges until stuck, and add each node to the answer as you back out of it.

```python
from collections import defaultdict

def find_itinerary(tickets: list[list[str]]) -> list[str]:
    """LeetCode 332: use every ticket once, starting at JFK, lexically smallest itinerary."""
    graph = defaultdict(list)
    for src, dst in sorted(tickets, reverse=True):
        graph[src].append(dst)                   # reversed sort → pop() gives the smallest
    route, stack = [], ["JFK"]
    while stack:
        while graph[stack[-1]]:
            stack.append(graph[stack[-1]].pop())
        route.append(stack.pop())                # stuck: this node is finished
    return route[::-1]

assert find_itinerary([["MUC", "LHR"], ["JFK", "MUC"], ["SFO", "SJC"], ["LHR", "SFO"]]) == \
    ["JFK", "MUC", "LHR", "SFO", "SJC"]
assert find_itinerary([["JFK", "SFO"], ["JFK", "ATL"], ["SFO", "ATL"], ["ATL", "JFK"], ["ATL", "SFO"]]) == \
    ["JFK", "ATL", "JFK", "SFO", "ATL", "SFO"]
```

(A path visiting every **node** once — a Hamiltonian path — is NP-hard; for n ≤ 20 it's a bitmask DP.)

### LCA with binary lifting

For many "lowest common ancestor" or "k-th ancestor" queries on a large tree, precompute `up[j][v]` = the 2ʲ-th ancestor of v. Any jump of k steps is a sum of powers of two, so it takes O(log n); LCA lifts the deeper node to the same depth, then lifts both while their ancestors differ. O(n log n) build, O(log n) per query.

```python
def build_lifting(parent: list[int]) -> tuple[list[list[int]], list[int]]:
    """parent[root] = root. Assumes nodes are numbered so that parent[v] < v (e.g., BFS order)."""
    n, log = len(parent), max(1, len(parent).bit_length())
    up = [parent[:]]
    for _ in range(1, log):
        prev = up[-1]
        up.append([prev[prev[v]] for v in range(n)])
    depth = [0] * n
    for v in range(1, n):
        depth[v] = depth[parent[v]] + 1
    return up, depth

def kth_ancestor(up, v: int, k: int) -> int:
    for j in range(len(up)):
        if k >> j & 1:
            v = up[j][v]
    return v

def lca(up, depth, a: int, b: int) -> int:
    if depth[a] < depth[b]:
        a, b = b, a
    a = kth_ancestor(up, a, depth[a] - depth[b])
    if a == b:
        return a
    for j in reversed(range(len(up))):
        if up[j][a] != up[j][b]:
            a, b = up[j][a], up[j][b]
    return up[0][a]

#        0
#      /   \
#     1     2
#    / \     \
#   3   4     5
#   |
#   6
parent = [0, 0, 0, 1, 1, 2, 3]
up, depth = build_lifting(parent)
assert kth_ancestor(up, 6, 2) == 1 and kth_ancestor(up, 6, 3) == 0
assert lca(up, depth, 6, 4) == 1 and lca(up, depth, 6, 5) == 0 and lca(up, depth, 3, 6) == 3
```

### Maximum flow (know the idea)

Max flow asks how much can be pushed from a source to a sink through edges with capacities. **Ford–Fulkerson**: while there's a path with spare capacity in the **residual graph** (which includes reverse edges that let you undo earlier choices), push the bottleneck amount along it. Using BFS to pick paths (**Edmonds–Karp**) gives O(V·E²). The **max-flow = min-cut** theorem says the answer equals the cheapest set of edges whose removal separates source and sink. Bipartite matching (assign workers to jobs) is max flow with capacity-1 edges. Rare in interviews; recognising "this is a matching / flow problem" is usually enough.

```python
from collections import deque

def max_flow(cap: list[list[int]], s: int, t: int) -> int:
    n, flow = len(cap), 0
    residual = [row[:] for row in cap]
    while True:
        parent = [-1] * n
        parent[s] = s
        q = deque([s])
        while q and parent[t] == -1:                 # BFS for an augmenting path
            u = q.popleft()
            for v in range(n):
                if parent[v] == -1 and residual[u][v] > 0:
                    parent[v] = u
                    q.append(v)
        if parent[t] == -1:
            return flow
        bottleneck, v = float("inf"), t
        while v != s:
            bottleneck, v = min(bottleneck, residual[parent[v]][v]), parent[v]
        v = t
        while v != s:
            residual[parent[v]][v] -= bottleneck
            residual[v][parent[v]] += bottleneck     # reverse edge: lets later paths undo this
            v = parent[v]
        flow += bottleneck

capacity = [[0, 10, 10, 0, 0, 0],
            [0, 0, 2, 4, 8, 0],
            [0, 0, 0, 0, 9, 0],
            [0, 0, 0, 0, 0, 10],
            [0, 0, 0, 6, 0, 10],
            [0, 0, 0, 0, 0, 0]]
assert max_flow(capacity, 0, 5) == 19
```


## Advanced dynamic programming


### Digit DP

"Count the integers in [0, N] whose digits satisfy some property" — N can be 10¹⁸, so you can't loop. Build the number **digit by digit from the left**, tracking: the position, whatever the property needs (sum so far, last digit, a mask of used digits), and a **`tight`** flag meaning "every digit so far equals N's digit, so the next digit is capped by N's". Memoize on that state. States ≈ digits × property values × 2.

```python
from functools import cache

def count_digit_sum(n: int, target: int) -> int:
    """How many integers in [0, n] have digit sum == target."""
    digits = list(map(int, str(n)))

    @cache
    def go(pos: int, total: int, tight: bool) -> int:
        if total > target:
            return 0
        if pos == len(digits):
            return int(total == target)
        limit = digits[pos] if tight else 9
        return sum(go(pos + 1, total + d, tight and d == limit) for d in range(limit + 1))

    return go(0, 0, True)

def brute(n: int, target: int) -> int:
    return sum(1 for x in range(n + 1) if sum(map(int, str(x))) == target)

assert all(count_digit_sum(n, t) == brute(n, t) for n in (0, 9, 57, 1000, 4321) for t in range(0, 15))
from math import comb
assert count_digit_sum(10**18, 9) == comb(26, 9)              # instant, despite N = 10^18
# (stars and bars: 9 units spread over 18 digit positions = C(9 + 17, 17))
```

For "count in [L, R]", compute `f(R) − f(L − 1)`. Leading zeros need an extra `started` flag when the property depends on them (e.g., "no repeated digits").

### Monotonic-deque optimisation

When a DP transition is `dp[i] = best of dp[j] for j in a sliding window + something`, scanning the window makes it O(n·k). Keep the window's candidates in a **monotonic deque** ([Monotonic Deque — Sliding Window Max/Min](linear.md#monotonic-deque--sliding-window-maxmin)) and each step becomes O(1) amortized.

```python
from collections import deque

def max_result(nums: list[int], k: int) -> int:
    """LeetCode 1696 (Jump Game VI): dp[i] = nums[i] + max(dp[i-k..i-1])."""
    dp, dq = [0] * len(nums), deque([0])           # dq holds indices, dp values decreasing
    dp[0] = nums[0]
    for i in range(1, len(nums)):
        if dq[0] < i - k:
            dq.popleft()                           # fell out of the window
        dp[i] = nums[i] + dp[dq[0]]
        while dq and dp[dq[-1]] <= dp[i]:
            dq.pop()                               # dominated: older and not better
        dq.append(i)
    return dp[-1]

assert max_result([1, -1, -2, 4, -7, 3], 2) == 7
assert max_result([10, -5, -2, 4, 0, 3], 3) == 17
```

Other transition speed-ups worth naming (rare in interviews): convex hull trick (linear functions), divide-and-conquer optimisation, Knuth's optimisation for some interval DPs.

### Meet in the middle

Subsets of 40 items is 2⁴⁰ ≈ 10¹² — too many. Split the items in half, enumerate the 2²⁰ subset sums of each half, sort one side, and for each sum on the other side **binary-search** for the best partner. O(2^(n/2) · n).

```python
from bisect import bisect_left

def closest_subsequence_sum(nums: list[int], goal: int) -> int:
    """LeetCode 1755: min |subset sum − goal|."""
    def sums(arr):
        out = [0]
        for x in arr:
            out += [s + x for s in out]
        return out
    left, right = sums(nums[: len(nums) // 2]), sorted(sums(nums[len(nums) // 2:]))
    best = abs(goal)
    for s in left:
        i = bisect_left(right, goal - s)
        for j in (i - 1, i):
            if 0 <= j < len(right):
                best = min(best, abs(s + right[j] - goal))
    return best

assert closest_subsequence_sum([5, -7, 3, 5], 6) == 0
assert closest_subsequence_sum([7, -9, 15, -2], -5) == 1
assert closest_subsequence_sum([1, 2, 3], -7) == 7
```

### DP over a DAG and memoized DFS

Any DP is a shortest/longest path problem on the DAG of its states. When the dependency order isn't obvious (a grid where you can move to any larger neighbour), **memoized DFS** computes states in the right order automatically — no need to find a topological order by hand.

```python
from functools import cache

def longest_increasing_path(matrix: list[list[int]]) -> int:
    rows, cols = len(matrix), len(matrix[0])

    @cache
    def from_cell(r: int, c: int) -> int:
        best = 1
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < rows and 0 <= nc < cols and matrix[nr][nc] > matrix[r][c]:
                best = max(best, 1 + from_cell(nr, nc))
        return best

    return max(from_cell(r, c) for r in range(rows) for c in range(cols))

assert longest_increasing_path([[9, 9, 4], [6, 6, 8], [2, 1, 1]]) == 4      # 1 → 2 → 6 → 9
assert longest_increasing_path([[3, 4, 5], [3, 2, 6], [2, 2, 1]]) == 4
```

"Strictly increasing" is what makes the state graph acyclic. With `>=` the recursion would loop — a quick check for any memoized DFS.


## Ordered sets, balanced BSTs and skip lists


### Why you sometimes need an ordered set

A hash set answers "is x present?"; a heap answers "what's the smallest?". Some problems need **both dynamic updates and order queries**: "the largest value ≤ x", "how many values lie in [a, b]", "the median of a changing window". That's an **ordered set**: Java's `TreeMap`/`TreeSet`, C++'s `std::set`/`std::map`, both balanced BSTs with O(log n) insert, delete, floor and ceiling.

| Structure | How it stays balanced | Notes |
|---|---|---|
| AVL tree | Heights of children differ by ≤ 1; rotations after each change | Strictly balanced → fastest lookups |
| Red-black tree | Colouring rules keep the longest path ≤ 2× the shortest | Fewer rotations; behind Java `TreeMap`, C++ `std::map`, Linux's scheduler |
| Treap | BST by key + heap by a random priority | Simple to code; balanced in expectation |
| Skip list | Sorted linked lists in levels; each node promoted with probability ½ | Balanced in expectation; easy to make concurrent — used by Redis sorted sets and Java's `ConcurrentSkipListMap` |
| B-tree | Many keys per node, all leaves at the same depth | Built for disks — database indexes |

You won't be asked to code a red-black tree. You may be asked **which structure** to use, and in Python you need a workaround, because the standard library has no ordered set.

### Python workarounds

- **`bisect` on a sorted list**: lookups are O(log n), but inserts and deletes are O(n) because elements shift. Fine up to ~10⁵ operations in practice (the shifting is a fast memory move).
- **`sortedcontainers.SortedList`** (third-party, allowed on LeetCode): O(log n)-ish inserts and deletes, plus `bisect_left`, indexing and `irange`. Say if you're relying on it.
- **Two heaps** for running medians ([Pattern 2: Two Heaps](linkedlist-trees-tries.md#pattern-2-two-heaps)), with lazy deletion for sliding windows.
- **Fenwick tree over compressed values** for "how many ≤ x" with updates ([Fenwick tree (binary indexed tree)](#fenwick-tree-binary-indexed-tree)).

```python
from bisect import bisect_left, bisect_right, insort

class MyCalendar:
    """LeetCode 729: book [start, end) if it doesn't overlap — floor/ceiling on a sorted list."""
    def __init__(self):
        self.starts, self.ends = [], []

    def book(self, start: int, end: int) -> bool:
        i = bisect_right(self.starts, start)
        if i > 0 and self.ends[i - 1] > start:           # previous booking runs into us
            return False
        if i < len(self.starts) and self.starts[i] < end:  # next booking starts before we end
            return False
        self.starts.insert(i, start)
        self.ends.insert(i, end)
        return True

cal = MyCalendar()
assert [cal.book(*b) for b in [(10, 20), (15, 25), (20, 30), (5, 10), (5, 11)]] == \
    [True, False, True, True, False]

window = []
for x in [5, 1, 4]:
    insort(window, x)
assert window == [1, 4, 5] and bisect_left(window, 4) == 1      # rank of 4
```

### A skip list from scratch

Asked occasionally on its own (LeetCode 1206) and a good way to show you understand "balanced in expectation". Each node gets a random height; searching starts at the top level and drops down whenever the next node would overshoot. Expected O(log n) for search, insert and delete.

```python
import random

class Node:
    __slots__ = ("val", "next")
    def __init__(self, val, height):
        self.val, self.next = val, [None] * height

class Skiplist:
    MAX_LEVEL = 16

    def __init__(self, seed: int = 0):
        self.head = Node(float("-inf"), self.MAX_LEVEL)
        self.level = 1
        self.rng = random.Random(seed)

    def _random_height(self) -> int:
        h = 1
        while h < self.MAX_LEVEL and self.rng.random() < 0.5:
            h += 1
        return h

    def _predecessors(self, target) -> list[Node]:
        """For each level, the last node with val < target."""
        update, node = [self.head] * self.MAX_LEVEL, self.head
        for lvl in reversed(range(self.level)):
            while node.next[lvl] and node.next[lvl].val < target:
                node = node.next[lvl]
            update[lvl] = node
        return update

    def search(self, target) -> bool:
        nxt = self._predecessors(target)[0].next[0]
        return nxt is not None and nxt.val == target

    def add(self, num) -> None:
        update, h = self._predecessors(num), self._random_height()
        self.level = max(self.level, h)
        node = Node(num, h)
        for lvl in range(h):
            node.next[lvl], update[lvl].next[lvl] = update[lvl].next[lvl], node

    def erase(self, num) -> bool:
        update = self._predecessors(num)
        node = update[0].next[0]
        if node is None or node.val != num:
            return False
        for lvl in range(len(node.next)):
            if update[lvl].next[lvl] is node:
                update[lvl].next[lvl] = node.next[lvl]
        return True

    def items(self) -> list:
        out, node = [], self.head.next[0]
        while node:
            out.append(node.val)
            node = node.next[0]
        return out

sl = Skiplist()
for x in [30, 10, 20, 10, 50]:
    sl.add(x)
assert sl.items() == [10, 10, 20, 30, 50]
assert sl.search(20) and not sl.search(25)
assert sl.erase(10) and sl.items() == [10, 20, 30, 50]
assert not sl.erase(99)

big = Skiplist(seed=1)
values = random.Random(2).sample(range(10**6), 5000)
for v in values:
    big.add(v)
assert big.items() == sorted(values) and big.level <= Skiplist.MAX_LEVEL
```


## Randomized and streaming algorithms


### Shuffling and weighted picks

- **Fisher–Yates shuffle:** for i from the end down, swap `a[i]` with a random index in `[0, i]`. Every permutation is equally likely, O(n). The common bug — swapping with any index in `[0, n)` — produces n^n equally likely swap sequences, which can't divide evenly into n! permutations, so some orders come up more often.
- **Weighted random pick:** build prefix sums of the weights, draw a random number in `[0, total)`, and binary-search the prefix sums.

```python
import random
from bisect import bisect_right
from collections import Counter
from itertools import accumulate

def fisher_yates(a: list, rng: random.Random) -> list:
    a = a[:]
    for i in range(len(a) - 1, 0, -1):
        j = rng.randint(0, i)
        a[i], a[j] = a[j], a[i]
    return a

class WeightedPicker:
    def __init__(self, weights: list[int], rng: random.Random):
        self.prefix, self.rng = list(accumulate(weights)), rng

    def pick(self) -> int:
        return bisect_right(self.prefix, self.rng.random() * self.prefix[-1])

rng = random.Random(42)
counts = Counter(tuple(fisher_yates([1, 2, 3], rng)) for _ in range(60_000))
assert len(counts) == 6 and all(9_000 < c < 11_000 for c in counts.values())    # all 6 orders ~equally
picks = Counter(WeightedPicker([1, 3], rng).pick() for _ in range(40_000))
assert 0.72 < picks[1] / 40_000 < 0.78                                           # ≈ 3/4
```

### Reservoir sampling

Pick k items uniformly from a stream of **unknown length** in one pass and O(k) memory: keep the first k; for the i-th item (1-based, i > k), replace a random slot with probability k/i. Every item ends up in the sample with probability k/n. Used for "random node from a linked list" and for sampling logs or events in real systems.

```python
import random
from collections import Counter

def reservoir_sample(stream, k: int, rng: random.Random) -> list:
    sample = []
    for i, item in enumerate(stream, 1):
        if i <= k:
            sample.append(item)
        else:
            j = rng.randint(1, i)
            if j <= k:
                sample[j - 1] = item
    return sample

rng = random.Random(7)
hits = Counter(x for _ in range(20_000) for x in reservoir_sample(range(10), 3, rng))
assert all(5_400 < hits[x] < 6_600 for x in range(10))     # each item chosen ≈ 3/10 of the time
```

### Majority vote and O(1)-random sets

- **Boyer–Moore majority vote:** find the element appearing more than n/2 times in O(n) time and O(1) space by pairing off different elements — whatever survives is the only possible majority (verify with a second pass if a majority isn't guaranteed). The generalisation with k − 1 candidates finds everything appearing more than n/k times.
- **Insert, delete, getRandom in O(1):** a list for random access plus a dict from value to index; delete swaps the element with the last one before popping.

```python
import random

def majority(nums: list[int]) -> int:
    candidate, count = None, 0
    for x in nums:
        if count == 0:
            candidate = x
        count += 1 if x == candidate else -1
    return candidate

class RandomizedSet:
    def __init__(self, rng: random.Random):
        self.items, self.index, self.rng = [], {}, rng

    def insert(self, val) -> bool:
        if val in self.index:
            return False
        self.index[val] = len(self.items)
        self.items.append(val)
        return True

    def remove(self, val) -> bool:
        if val not in self.index:
            return False
        i, last = self.index[val], self.items[-1]
        self.items[i], self.index[last] = last, i          # move the last element into the hole
        self.items.pop()
        del self.index[val]
        return True

    def get_random(self):
        return self.rng.choice(self.items)

assert majority([2, 2, 1, 1, 1, 2, 2]) == 2
rs = RandomizedSet(random.Random(0))
assert rs.insert(1) and not rs.insert(1) and rs.insert(2) and rs.remove(1) and not rs.remove(1)
assert rs.get_random() == 2 and rs.items == [2] and rs.index == {2: 0}
```

**Randomization as a defence:** randomized quickselect and quicksort ([Quickselect](linear.md#quickselect)) pick random pivots so no fixed input triggers the O(n²) worst case; hash tables in production use randomized hash seeds for the same reason. The streaming sketches in [Space-efficient structures at scale](#space-efficient-structures-at-scale) (Bloom filters) and in the HLD guide (HyperLogLog, Count-Min) trade a little accuracy for tiny memory.
