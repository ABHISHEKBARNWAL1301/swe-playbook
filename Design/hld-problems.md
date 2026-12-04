# HLD practice problems

Classic system design problems with full solutions.

## Contents

- [Problem: URL shortener (TinyURL / bit.ly)](#problem-url-shortener-tinyurl--bitly)
- [Problem: Ticket booking (BookMyShow / Ticketmaster)](#problem-ticket-booking-bookmyshow--ticketmaster)
- [Problem: Hotel / Airbnb booking](#problem-hotel--airbnb-booking)
- [Problem: Unique ID generator (distributed)](#problem-unique-id-generator-distributed)
- [Problem: Distributed cache / key-value store](#problem-distributed-cache--key-value-store)
- [Problem: Payment system / digital wallet](#problem-payment-system--digital-wallet)
- [Problem: E-commerce checkout + inventory (flash sale)](#problem-e-commerce-checkout--inventory-flash-sale)
- [Problem: Stock exchange / order matching engine](#problem-stock-exchange--order-matching-engine)
- [Problem: Distributed job scheduler (cron at scale)](#problem-distributed-job-scheduler-cron-at-scale)
- [Problem: Online code judge (LeetCode-style)](#problem-online-code-judge-leetcode-style)
- [Problem: Notification system](#problem-notification-system)
- [Problem: Chat / messaging (WhatsApp, Slack)](#problem-chat--messaging-whatsapp-slack)
- [Problem: News feed (Twitter / Instagram home timeline)](#problem-news-feed-twitter--instagram-home-timeline)
- [Problem: Collaborative editor (Google Docs)](#problem-collaborative-editor-google-docs)
- [Problem: Metrics, logging, and monitoring system](#problem-metrics-logging-and-monitoring-system)
- [Problem: Ad click aggregation](#problem-ad-click-aggregation)
- [Problem: Distributed message queue (design Kafka)](#problem-distributed-message-queue-design-kafka)
- [Problem: Video streaming (YouTube / Netflix)](#problem-video-streaming-youtube--netflix)
- [Problem: Video calling (Zoom / Google Meet)](#problem-video-calling-zoom--google-meet)
- [Problem: File storage & sync (Dropbox / Google Drive)](#problem-file-storage--sync-dropbox--google-drive)
- [Problem: Typeahead / search autocomplete](#problem-typeahead--search-autocomplete)
- [Problem: Web crawler](#problem-web-crawler)
- [Problem: Distributed counter (likes, views)](#problem-distributed-counter-likes-views)
- [Problem: Leaderboard, top-K, trending](#problem-leaderboard-top-k-trending)
- [Problem: Proximity service (Yelp, "restaurants near me")](#problem-proximity-service-yelp-restaurants-near-me)
- [Problem: Ride hailing (Uber / Lyft)](#problem-ride-hailing-uber--lyft)
- [Problem: Food delivery (Swiggy / DoorDash)](#problem-food-delivery-swiggy--doordash)
- [Problem: Maps and ETA (Google Maps)](#problem-maps-and-eta-google-maps)
- [Problem: Rate limiter (distributed)](#problem-rate-limiter-distributed)

---

## Problem: URL shortener (TinyURL / bit.ly)

**How often asked:** very common · **Builds on:** [REST](api-design.md#rest), [Read and write patterns](caching-and-search.md#read-and-write-patterns), [Choosing a database](databases.md#choosing-a-database), [Unique ID generation](distributed-systems.md#unique-id-generation)

**Requirements**
- Functional: create a short URL for a long URL; redirect short → long; optional custom alias; optional expiry.
- Out of scope: accounts/billing, detailed analytics dashboard (mention as an extension).
- Non-functional: redirect p99 < 50 ms; 99.99% available for redirects; short codes unique; codes shouldn't be trivially enumerable.

**Estimates**
- Writes: 100M/day ≈ 1.2K/s average (peak ~3K/s). Reads at 100:1 → ≈ 120K/s average, ~300K/s peak.
- Storage: 180B URLs over 5 years × 500 B ≈ 90 TB.
- Code length: base62^7 ≈ 3.5 trillion → 7 chars.
- Cache: 20% of daily-read URLs × 500 B — a few tens of GB → fits a Redis cluster.

**API**
```
POST /v1/urls
  body: { long_url, custom_alias?, expires_at? }
  201:  { code, short_url, expires_at }
  409:  alias taken
GET /{code}
  302 Location: <long_url>      (404 if unknown, 410 if expired)
```
- **301 vs 302:** 301 is cached by browsers → fewer hits on your servers, but you can't count clicks or change the target. 302 → every click comes to you. Use 302 if analytics or editing matter.

**Data model**
```
urls: code (PK, varchar 7–16) | long_url | owner_id | created_at | expires_at
```
- Pure key-value access by `code` → DynamoDB/Cassandra (easy horizontal scale) or sharded Postgres (shard by `code`).
- Optional index `long_url_hash → code` if the same long URL must return the same code.

**Architecture**
```
              ┌──────────────► Write service ──► ID range allocator (ZooKeeper/DB)
Client ─► LB ─┤                     │
              │                     └──► URL store (sharded by code)
              └──────────────► Redirect service ──► Redis (code → long_url)
                                     │                 │ miss
                                     │                 └──► URL store
                                     └──► Kafka "clicks" ──► analytics (optional)
```

**Write flow:** validate URL (scheme, length, blocklist) → get a unique ID → base62-encode → store row → return.

**Read flow:** Redis lookup → hit: 302 → miss: DB lookup → fill cache → 302. Unknown codes are negative-cached for a minute.

**Deep dive 1: generating unique codes**

| Approach | How | Pros | Cons |
|---|---|---|---|
| Hash + truncate | `base62(sha256(long_url))[:7]` | Same URL → same code; stateless | Collisions → check DB, append salt, retry |
| Global counter + base62 | DB sequence → encode | No collisions | Single bottleneck; sequential (guessable) |
| **Range allocation** | Each write server leases a block (e.g., 1M IDs) from ZooKeeper/a DB row; hands them out locally | No per-request coordination, no collisions | IDs in an unused block are lost on crash (fine) |
| Pre-generated key service | Offline job fills a table with random unused codes; servers fetch batches | Random codes, no collisions | Extra service and storage |

- **Choose:** range allocation + base62. To make codes hard to enumerate casually, run each ID through a **permutation of exactly [0, 62^7)** before encoding — for example, multiply by a secret number coprime to 62^7 (mod 62^7), or use a small Feistel network with a secret key. Every ID maps to a unique 7-character code. This is obfuscation, not security: anyone who sees enough codes could work out a simple multiplier, so never rely on codes being secret.
- Custom alias: insert with a unique constraint on `code`; 409 on conflict. Reserve words (`api`, `admin`).

**Deep dive 2: the redirect path at 120K–300K QPS**
- Stateless redirect servers behind an L7 LB, scaled horizontally.
- Redis cluster with LRU eviction; hit ratio > 90% because traffic is skewed (Zipf).
- In-process LRU on each redirect server for the hottest few thousand codes (saves a network hop).
- DB is rarely touched.

**Deep dive 3: expiry and cleanup**
- Check `expires_at` on read → 410.
- Background job deletes expired rows in batches; or DB-native TTL (DynamoDB/Cassandra TTL).

**Failures**
- Redis down → fall back to DB with a rate limit (protect DB), circuit breaker.
- Allocator down → servers still have leased ranges for a while; lease the next range early (at 80% used).

**Follow-ups**
- *Analytics?* Redirect service emits click events (code, time, referrer, country from IP, user agent) to Kafka asynchronously → stream aggregation per code per minute → OLAP store (ClickHouse). Never block the redirect on analytics.
- *Abuse (phishing links)?* Check against a safe-browsing list on create and periodically; rate-limit creation per IP/API key; allow takedown.
- *Same URL by different users?* Usually different codes (per-user analytics). Global dedup only if required.
- *Multi-region?* Replicate the URL store globally (reads local); writes go to a home region or use region-prefixed ID ranges so no coordination is needed.

#### Why not just hash the URL?

It's the first idea everyone has, so it's worth knowing exactly why it fails. Take the first 7 base62 characters of a hash: that's about 3.5 trillion possible codes. Sounds huge — but collisions follow the birthday paradox. With n codes already issued out of N possible, the expected number of colliding pairs is roughly n² / 2N:

```python
N = 62 ** 7                      # possible 7-char codes
for n in (1_000_000, 100_000_000, 1_000_000_000):
    expected_collisions = n * n / (2 * N)
    print(f"{n:>13,} URLs → ~{expected_collisions:,.0f} collisions")
assert 1_000_000 ** 2 / (2 * N) < 1               # a million URLs: probably fine
assert 1_000_000_000 ** 2 / (2 * N) > 100_000      # a billion: guaranteed, constantly
```

So hashing works only with a collision check on every insert (read before write, retry with a salt), which adds a database round trip and a race between two writers that pick the same code. A counter can't collide by construction — which is why the counter/range-allocation design wins at scale. Hashing still has one real advantage: the same long URL always maps to the same code, if that's a requirement.

#### The part people skip: abuse

Public shorteners are attractive to spammers and phishers, because a short link hides where it goes. Real services spend a surprising share of effort here: checking destinations against malware/phishing lists at creation time and periodically afterwards, rate-limiting creation per account/IP, showing interstitial warning pages for flagged links, and handling takedown requests. Mentioning this unprompted is a cheap way to show product sense.


## Problem: Ticket booking (BookMyShow / Ticketmaster)

**How often asked:** very common · **Builds on:** [Isolation levels and anomalies](databases.md#isolation-levels-and-anomalies), [Idempotency](api-design.md#idempotency), [Cache problems you must know](caching-and-search.md#cache-problems-you-must-know)

**Requirements**
- Browse events/shows by city; view seat map with availability; select seats → **hold for 10 min** → pay → confirm → e-ticket; cancellation/refund.
- Non-functional: **never double-book**; handle flash sales (1M users for 50K seats); browsing can be slightly stale; holds must expire reliably.

**Estimates**
- Normal: a few thousand bookings/min. Flash sale: 1M concurrent users, hundreds of thousands of hold attempts in the first minutes, mostly on the same few rows → contention is the problem, not total volume.

**API**
```
GET  /v1/events?city=&date=
GET  /v1/shows/{id}/seats                 → seat map with status (cached 1–2 s)
POST /v1/shows/{id}/holds  { seat_ids }   → 201 { hold_id, expires_at } | 409 { unavailable_seats }
POST /v1/holds/{id}/payment-intent        → { client_secret }      (idempotency key header)
POST /v1/payments/webhook                 (PSP → us)
GET  /v1/bookings/{id}
POST /v1/bookings/{id}/cancel
```

**Data model (PostgreSQL — transactions needed)**
```
venues, screens, seats(seat_id, screen_id, row, number, type)
shows(show_id, event_id, screen_id, starts_at)
show_seats(show_id, seat_id, status, hold_id, hold_expires_at, booking_id, version)   PK (show_id, seat_id)
holds(hold_id, user_id, show_id, seat_ids, expires_at, status)
bookings(booking_id, hold_id UNIQUE, user_id, show_id, amount, status, payment_id, created_at)
```

**Hold (the core)**
```sql
BEGIN;
UPDATE show_seats
SET status = 'HELD', hold_id = :hold, hold_expires_at = now() + interval '10 minutes'
WHERE show_id = :show
  AND seat_id = ANY(:seats)
  AND (status = 'AVAILABLE' OR (status = 'HELD' AND hold_expires_at < now()));
-- application checks: rows_updated == len(:seats) ? COMMIT : ROLLBACK (409)
COMMIT;
```
- The conditional `UPDATE` locks the rows; concurrent requests on the same seats serialize on those row locks; the loser updates fewer rows → rollback → 409. **All-or-nothing.**
- Expired holds count as available in the `WHERE` → expiry works even if the sweeper is late. A sweeper job also resets expired holds for clean seat maps.

**Confirm**
1. Client pays (PSP) using an idempotency key = `hold_id`.
2. Webhook → in one transaction: `UPDATE show_seats SET status='BOOKED', booking_id=:b WHERE hold_id=:hold AND status='HELD' AND hold_expires_at > now()` must update all seats → insert booking.
3. If the hold already expired (payment too slow) → refund automatically (compensation) and notify.
4. Webhooks retry → handler is idempotent (`bookings.hold_id` is unique).

**Flash sale design**
- **Virtual waiting room:** users get a queue token; a gatekeeper admits N users/minute to the seat-selection page (Redis sorted set by arrival time). Protects the DB and is fairer.
- Seat map served from cache (1–2 s TTL) — display only; the hold is the source of truth.
- Option for extreme contention: holds in **Redis** (`SET seat:{show}:{seat} {hold} NX EX 600` via Lua for multiple seats) then persist bookings to the DB. Faster, but two systems must agree → reconciliation job.
- Per-user limits (max 6 tickets), bot protection (CAPTCHA at the edge), idempotent APIs.

**Follow-ups**
- *Why not lock when the seat map opens?* Browsers would hold seats they never buy; lock only on explicit selection with a short TTL.
- *Payment succeeded but our service crashed?* PSP webhook retries; reconciliation compares PSP records with bookings and fixes or refunds.
- *General admission (no seat numbers)?* Inventory counter: `UPDATE ticket_types SET sold = sold + :n WHERE id = ? AND sold + :n <= capacity`.

#### Why the database, and not a distributed lock per seat?

A tempting design: acquire a Redis lock `lock:show:42:seat:A7`, check the seat in the DB, update it, release the lock. It adds a second system that must agree with the database, and the lock can expire while the holder is paused ([Distributed locks](distributed-systems.md#distributed-locks)) — then two users both "own" the seat. The conditional `UPDATE … WHERE status = 'AVAILABLE'` makes the database itself the arbiter: one statement, one source of truth, no lease timing to reason about. Reach for Redis holds only when contention is so extreme that the database can't keep up, and then treat Redis as a fast pre-filter with the DB still deciding.

#### What really breaks on sale day

The hard part of a big on-sale isn't the booking transaction — it's that demand is enormous for a few minutes and much of it is automated. When Taylor Swift's Eras Tour presale opened on Ticketmaster in November 2022, demand (including large amounts of bot traffic) far exceeded what the system had been prepared for; queues stalled, the general sale was cancelled, and the incident became a public controversy. The design lessons that came out of incidents like this are exactly the ones in this chapter: a **virtual waiting room** that admits users at a rate the inventory system can handle, **bot filtering before** the queue, per-account limits, and treating "fair queueing" as a product requirement rather than an afterthought.


## Problem: Hotel / Airbnb booking

**How often asked:** common · **Builds on:** [Tables, keys and relationships](databases.md#tables-keys-and-relationships), [Isolation levels and anomalies](databases.md#isolation-levels-and-anomalies), [Idempotency](api-design.md#idempotency), [Elasticsearch architecture](caching-and-search.md#elasticsearch-architecture)

**Requirements:** search listings by location/dates/guests/price; view listing; book dates; host calendar; payments; reviews.

**Search**
- Elasticsearch: geo filter (bounding box/radius), price range, amenities, plus **availability**.
- Availability is hard to keep in the search index precisely → store a coarse availability bitmap per listing (next 365 days) in the doc, updated asynchronously; the booking step re-checks against the DB.

**Data model**
```
listings(listing_id, host_id, location, price, capacity, ...)
availability(listing_id, date, status, price_override)          PK(listing_id, date)
bookings(booking_id, listing_id, guest_id, check_in, check_out, status, amount)
```

**Booking without overlap**
- Option A: lock dates — `UPDATE availability SET status='BOOKED', booking_id=:b WHERE listing_id=:l AND date >= :in AND date < :out AND status='AVAILABLE'` must update exactly (out − in) rows; else rollback.
- Option B: Postgres exclusion constraint on a date range:
  ```sql
  ALTER TABLE bookings ADD CONSTRAINT no_overlap
  EXCLUDE USING gist (listing_id WITH =, daterange(check_in, check_out) WITH &&)
  -- needs: CREATE EXTENSION btree_gist;  (lets a GiST index handle "=" on plain columns)
  WHERE (status IN ('PENDING', 'CONFIRMED'));
  ```
  The DB itself rejects overlapping bookings.
- Pending booking holds dates for 15 min while payment completes; then confirm or release.

**Hotel variant:** room *types* with counts instead of unique listings → inventory per (hotel, room_type, date): `UPDATE ... SET booked = booked + 1 WHERE booked < total` for every night in one transaction. Overbooking allowance is a business rule (e.g., 105%).

#### Two ways to stop double bookings — and why you might pick each

- **One row per (listing, night)** and update all nights of the stay in one transaction. Easy to understand, makes "is anything free in May?" a simple query, and lets you price each night differently. Cost: a 30-night stay touches 30 rows, and you must pre-create rows for the calendar.
- **One row per booking with a range-exclusion constraint** (`EXCLUDE USING gist (listing_id WITH =, stay WITH &&)` in Postgres). The database refuses overlapping ranges itself; no calendar rows to maintain. Cost: Postgres-specific, and "find free listings" needs range queries.

Neither is wrong — the first is common when per-night pricing and availability calendars are core features (as in hotel inventory systems); the second is elegant when bookings are the main thing you store.

#### Paying exactly once

Airbnb wrote about this in "Avoiding Double Payments in a Distributed Payments System" (2019): payments flow through several services, and a retry at any hop could charge a guest twice. Their answer was an idempotency library used across services — the same idempotency-key pattern described in [Idempotency](api-design.md#idempotency), applied consistently rather than per endpoint. The interview takeaway: in booking systems, the booking itself and the payment are two different "exactly once" problems, and you need both.


## Problem: Unique ID generator (distributed)

**How often asked:** occasional · **Builds on:** [Time and ordering](distributed-systems.md#time-and-ordering), [Unique ID generation](distributed-systems.md#unique-id-generation), [Indexes](databases.md#indexes)

- **Requirements:** 64-bit, unique across 1,000+ machines, roughly time-sortable, 10K+ IDs/s per machine, no central bottleneck.
- **Design:** Snowflake — 41-bit timestamp (ms since custom epoch), 10-bit worker ID, 12-bit sequence.
- **Worker IDs:** assigned at startup from ZooKeeper/etcd (ephemeral node) or from the pod ordinal; must be unique — duplicates = duplicate IDs.
- **Same millisecond overflow:** sequence hits 4,096 → wait for the next millisecond.
- **Clock moves backwards (NTP):** refuse to generate (or wait) until the clock passes the last timestamp; alert.
- **Alternatives:** UUIDv7 (no coordination, 128-bit), DB range allocation (compact, gaps on crash).

#### Where these IDs came from

- **Twitter Snowflake (2010).** Twitter built Snowflake while moving storage from MySQL to Cassandra, which has no auto-increment. They needed IDs that were unique across many machines, roughly time-ordered (so timelines sort naturally), and fit in 64 bits. The layout in this chapter is essentially theirs, and the name stuck: Discord, for example, calls its IDs "snowflakes" and uses the same idea.
- **Instagram and Pinterest** embedded the shard number inside each ID ([How companies actually sharded](databases.md#how-companies-actually-sharded)). **MongoDB ObjectId** packs a timestamp, a random value and a counter into 12 bytes — the same "time + uniqueness + sequence" idea.
- **UUIDv7** (standardized in RFC 9562, 2024) puts a millisecond timestamp in the high bits of a UUID. It gives you most of Snowflake's benefits with no machine-ID coordination at all, at the cost of 128 bits. For a new system that doesn't need 64-bit IDs, it's often the simplest good choice.

#### The subtle failure: duplicate machine IDs

Snowflake's guarantee depends entirely on no two live generators sharing a machine ID. If two containers both start with `machine_id = 7` (a copy-pasted config, an autoscaling template), they can produce identical IDs in the same millisecond. Lease machine IDs from a coordination service (ZooKeeper/etcd ephemeral nodes) or derive them from something unique (a StatefulSet ordinal), and alert if a generator's clock goes backwards.


## Problem: Distributed cache / key-value store

**How often asked:** very common · **Builds on:** [Consistent hashing in detail](databases.md#consistent-hashing-in-detail), [Leaderless (Dynamo-style)](databases.md#leaderless-dynamo-style), [Quorums](distributed-systems.md#quorums), [B-tree vs LSM-tree storage engines](databases.md#b-tree-vs-lsm-tree-storage-engines), [Redis in depth](caching-and-search.md#redis-in-depth)

Two flavors are asked: **"design Redis/Memcached cluster"** (in-memory cache) and **"design DynamoDB/Cassandra"** (durable KV). Cover the shared core, then the differences.

**Requirements**
- `put(key, value, ttl?)`, `get(key)`, `delete(key)`; values up to ~1 MB.
- Horizontally scalable to TBs and millions of ops/s; p99 < 5 ms; highly available; tunable consistency (durable flavor).

**Partitioning**
- Consistent hashing with virtual nodes (or fixed hash slots like Redis Cluster's 16,384).
- **Client-side routing:** smart clients hold the ring/slot map and talk to the owner directly (no proxy hop); refresh on `MOVED`/errors. Alternative: a proxy layer (Twemproxy, Envoy) — simpler clients, extra hop.

**Replication**
- Cache flavor: per shard one primary + replicas (async); failover by a coordinator (Sentinel-like) or consensus.
- Durable flavor: each key on N=3 nodes (next distinct nodes on the ring); **leaderless quorum** W=2, R=2.

**Durable flavor: write path**
1. Client → coordinator (any node, or the owner).
2. Coordinator sends to the N replicas; returns after W acks.
3. Each replica: append to **commit log (WAL)** → insert into **memtable** → ack. Memtable full → flush as an immutable sorted **SSTable**.
4. Background **compaction** merges SSTables, discards overwritten values and expired **tombstones**.

**Durable flavor: read path**
1. Coordinator queries R replicas.
2. Each replica checks memtable → SSTables newest-first, using **Bloom filters** to skip files and a sparse index to find the block.
3. Coordinator returns the newest version; stale replicas get **read repair**.

**Handling failures (durable)**
- **Gossip** for membership and failure detection.
- **Hinted handoff:** if a replica is down, another node stores the write plus a hint, forwards it on recovery.
- **Anti-entropy:** replicas compare **Merkle trees** per key range and sync only differing ranges.
- **Conflict resolution:** last-write-wins by timestamp (simple, may drop concurrent writes) or **vector clocks** returning siblings for the client to merge (e.g., union of shopping carts).

**Cache flavor specifics**
- Eviction per node: approximate LRU/LFU (sample a few keys, evict the best candidate) — exact LRU across millions of keys costs too much memory.
- TTL: lazy expiry on access + periodic random sampling of keys with TTLs.
- Memory management: slab allocator (Memcached) to limit fragmentation.
- Persistence optional (snapshots/AOF) for faster warm restarts.

**Hot keys and large values**
- Hot key → replicate across several nodes (`key#n`) or client-side local caching with a short TTL.
- Large values → chunk or compress; reject > limit.

**Follow-ups**
- *Adding a node?* It takes over vnode ranges; data streams from previous owners; reads fall back to old owners until the transfer completes.
- *Why not one big hash map?* Memory ceiling and a single point of failure.
- *Strong consistency option?* Leader per partition with Raft (like etcd/TiKV) instead of leaderless quorums — linearizable but lower write availability during partitions.

#### Two famous designs, two different goals

**Amazon Dynamo (2007 paper).** Amazon's shopping cart had one overriding requirement: always accept writes, even during failures — a lost "add to cart" is lost revenue. So Dynamo chose availability over consistency: consistent hashing with virtual nodes, sloppy quorums with hinted handoff, Merkle-tree anti-entropy, and **vector clocks** that keep conflicting versions and let the application merge them (for a cart: take the union of items, which occasionally brings back a deleted item — a trade-off Amazon accepted). Almost every leaderless store since (Cassandra, Riak, Voldemort) borrows from this paper.

Note that **DynamoDB** (2012), despite the name, is a different system: a managed service where each partition has a leader and replicas agree using Multi-Paxos, offering strongly consistent reads as an option. Its 2022 USENIX paper is a good read on running a database as a service.

**Facebook's memcache (2013 paper, "Scaling Memcache at Facebook").** Here the goal was read throughput for a social graph, with MySQL as the source of truth. Problems they hit and the fixes are textbook material:
- **Stale sets:** a slow client could write an old value into the cache after a newer delete. Fix: **leases** — the cache hands a token on a miss, and only the token holder may fill the key.
- **Thundering herds:** the same lease mechanism rate-limits refills of a hot key, so thousands of misses don't all hit MySQL.
- **Invalidation at scale:** instead of the application deleting cache keys, a daemon (McSqueal) tails the MySQL commit log and sends deletes — the CDC pattern from [Distributed transactions](distributed-systems.md#distributed-transactions).
- **Cross-region consistency:** replicas in other regions could serve stale data, so they added "remote markers" to route certain reads to the primary region.

If an interviewer asks "design a distributed cache", walking through why Facebook needed leases is a great way to show you understand more than the happy path.


## Problem: Payment system / digital wallet

**How often asked:** common · **Builds on:** [Idempotency](api-design.md#idempotency), [Isolation levels and anomalies](databases.md#isolation-levels-and-anomalies), [Distributed transactions](distributed-systems.md#distributed-transactions), [Exactly-once — the honest answer](distributed-systems.md#exactly-once--the-honest-answer)

**Requirements:** accept payments (cards via a PSP like Stripe/Razorpay), wallet balances and transfers, refunds, payouts to merchants, reconciliation. Non-functional: **never double-charge or lose money**, strong consistency, full audit trail, compliance (PCI — never store raw card numbers; the PSP tokenizes them).

**Data model**
```
payments:         payment_id | idempotency_key UNIQUE | merchant_id | user_id
                  | amount | currency | status | psp_ref | created_at
ledger_entries:   entry_id | txn_id | account_id | direction (DEBIT/CREDIT) | amount
                  | created_at      (append-only)
accounts:         account_id | owner
                  | type (USER_WALLET, MERCHANT, PLATFORM_FEES, PSP_CLEARING)
                  | balance (cached) | version
outbox:           id | event | payload | published
```

**Double-entry ledger**
- Every money movement writes ≥ 2 entries that **sum to zero** (debit one account, credit another). Example: user pays merchant ₹100 with 2% fee → debit user wallet 100, credit merchant 98, credit platform fees 2.
- Ledger is append-only; corrections are new reversing entries. Balances are derived from (and reconciled against) the ledger.

**Payment flow (card)**
1. Client → `POST /payments` with an idempotency key → create payment `PENDING`.
2. Call PSP with **our** idempotency key (PSP dedups too).
3. PSP result (sync response and/or webhook) → in one DB transaction: status `SUCCEEDED` + ledger entries + outbox event.
4. Unknown result (timeout) → status `UNKNOWN` → query PSP later; never blindly retry with a new key.

**Wallet transfer (internal)**
```sql
BEGIN;
-- fixed order avoids deadlocks
SELECT * FROM accounts WHERE account_id IN (:a, :b) ORDER BY account_id FOR UPDATE;
-- check balance(a) >= amount
INSERT INTO ledger_entries ... (debit a, credit b);
UPDATE accounts SET balance = balance - :amt, version = version + 1 WHERE account_id = :a;
UPDATE accounts SET balance = balance + :amt, version = version + 1 WHERE account_id = :b;
COMMIT;
```

**Reconciliation:** daily, compare our ledger with PSP settlement reports and bank statements; mismatches go to an exceptions queue for investigation. Every serious payment system has this.

**Other points:** state machine for payments (`CREATED → PENDING → SUCCEEDED/FAILED → REFUNDED`); sync replication for the ledger DB (RPO = 0); events via outbox; fraud/risk checks before charging; payouts batched to merchants.

#### Why not just store a balance column?

`UPDATE accounts SET balance = balance - 100` looks simpler than a ledger, and many early systems started that way. The trouble shows up later: when a balance is wrong, there's no record of how it got there; refunds, chargebacks, fees and currency conversions turn into special cases; and auditors (and regulators) want every movement explained. A double-entry ledger makes the balance a **derived value** — the sum of entries — so you can always answer "why is it this number?", replay history, and reconcile against the bank. Keep a cached balance column for fast reads if you like, but treat the ledger as the truth.

#### Retries are the real enemy

Stripe's 2017 post "Designing robust and predictable APIs with idempotency" (Brandur Leach) explains why every mutating Stripe API accepts an `Idempotency-Key`: a network failure between "card charged" and "response received" is indistinguishable from "charge never happened", and the only safe client behaviour is to retry — which must not charge twice. The same discipline applies internally: every hop between your services and your payment provider needs a key that survives retries.

#### The unknown outcome

The case candidates forget: you call the payment provider and the request **times out**. You don't know whether the card was charged. Don't mark it failed and don't retry with a new key. Mark it `UNKNOWN`, query the provider for that idempotency key (or wait for its webhook), and let a reconciliation job settle anything still unknown. Saying this in an interview signals real payments experience.


## Problem: E-commerce checkout + inventory (flash sale)

**How often asked:** common · **Builds on:** [Isolation levels and anomalies](databases.md#isolation-levels-and-anomalies), [Redis in depth](caching-and-search.md#redis-in-depth), [Distributed transactions](distributed-systems.md#distributed-transactions)

**Requirements:** catalog, cart, checkout with inventory reservation, payment, order; flash sales where 1M users want 10K units.

**Inventory correctness**
- Normal: `UPDATE inventory SET available = available - :n, reserved = reserved + :n WHERE sku = :s AND available >= :n` (atomic, no oversell).
- Reservation with TTL at checkout start; confirm on payment; release on timeout/failure (sweeper).

**Flash sale design**
```
Users ─► CDN (static product page) ─► Waiting room (admit N/s) ─► Sale API
   Sale API: Lua in Redis: if stock > 0 then DECR stock; record user (one per user) → token
           ─► Kafka "orders" ─► order workers (rate-controlled) ─► DB order + payment
```
- Redis absorbs the burst (100K+ ops/s); the DB sees only the winners at a controlled rate.
- Pre-load stock into Redis before the sale; reconcile with DB after.
- One unit per user (`SADD sale:{id}:buyers user` returns 0 if already bought).
- Payment timeout → return the unit to Redis stock.

**Order saga:** reserve inventory → charge → create order → notify; failures trigger compensations.

**Cart:** AP store (Redis/DynamoDB), merge guest cart on login; prices re-validated at checkout (never trust the cart's price).

#### Why the database alone struggles: one hot row

Every buyer of the flash-sale item updates the **same** inventory row. Row locks serialize those updates, so throughput is capped by how long each transaction holds the lock:

```python
# transaction holding the row lock: update + commit
lock_hold_ms = 5
max_updates_per_sec = 1000 / lock_hold_ms
# adding app servers doesn't help: they all queue on one row
assert max_updates_per_sec == 200
```

That's why flash-sale designs move the contended counter somewhere that can decrement atomically at memory speed (Redis + Lua), admit only the winners to the slower order pipeline, and keep the database as the durable record. Another option when you must stay in the database: **split the stock into N buckets** (`stock_bucket_0 … stock_bucket_9`, 10 units each) and have buyers pick a random bucket — contention drops roughly N-fold, at the cost of occasionally reporting "sold out" while one bucket still has stock (rebalance when a bucket empties).

#### Reserve or decrement at payment time?

- **Decrement at checkout start (reservation with TTL):** the user who reaches checkout is guaranteed the item; abandoned carts hold stock until the TTL expires. Right for flash sales and limited items.
- **Decrement at payment success:** stock is never held by browsers, but two users can both pay for the last unit — one gets an apology and a refund. Acceptable for plentiful items, painful for scarce ones.


## Problem: Stock exchange / order matching engine

**How often asked:** occasional (more common at trading and fintech companies) · **Builds on:** [Time and ordering](distributed-systems.md#time-and-ordering), [Event-driven patterns](distributed-systems.md#event-driven-patterns), [Leader-follower (primary-replica)](databases.md#leader-follower-primary-replica)

This one looks like a normal "high-throughput service" problem and isn't. The core requirement — **every order on a symbol must be processed in one exact, fair order** — pushes the design towards a single-threaded, in-memory component, which surprises people who reach for sharding and databases.

**Requirements**
- Clients place limit orders (buy 100 shares of X at ≤ ₹500) and market orders, and cancel them.
- Orders match by **price-time priority**: best price first; at the same price, whoever came first.
- Every trade is reported to both sides and published as market data (latest price, order book depth).
- Non-functional: deterministic and fair (same input → same trades), never lose an acknowledged order, latency in microseconds to low milliseconds, survives a machine failure without double-filling an order.

**Estimates**
- A busy exchange: thousands of symbols, millions of orders/s at peak, but **per symbol** usually tens of thousands/s — a single core can match that if it touches only memory.
- Market data fans out to many thousands of subscribers → multicast or a dedicated distribution tier.

**The order book**

For each symbol, two sides: bids (buyers, highest price first) and asks (sellers, lowest price first). Within a price level, a FIFO queue.

```text
        ASKS (sell)                      BIDS (buy)
  502.0 │ 300 (t=7)                 500.5 │ 200 (t=3), 100 (t=9)
  501.5 │ 100 (t=2), 50 (t=8)       500.0 │ 500 (t=1)
  ── spread ──  best ask 501.5 / best bid 500.5
A new BUY 120 @ 501.5 matches 100 from t=2, then 20 from t=8.
```

```python
import heapq
from dataclasses import dataclass, field
from itertools import count

@dataclass(order=True)
class Order:
    sort_key: tuple
    id: int = field(compare=False)
    side: str = field(compare=False)
    price: int = field(compare=False)        # in paise: never floats for money
    qty: int = field(compare=False)

class OrderBook:
    def __init__(self):
        # heaps; bids store -price for "highest first"
        self.bids, self.asks = [], []
        self.seq = count(1)                   # arrival sequence = time priority
        self.cancelled: set[int] = set()

    def place(self, side: str, price: int, qty: int) -> tuple[int, list[tuple]]:
        oid, trades = next(self.seq), []
        book = self.asks if side == "BUY" else self.bids
        crosses = (lambda best: price >= best.price) if side == "BUY" else (lambda best: price <= best.price)
        while qty and book:
            best = book[0]
            if best.id in self.cancelled:
                heapq.heappop(book)
                continue
            if not crosses(best):
                break
            fill = min(qty, best.qty)
            # trade at the resting order's price
            trades.append((oid, best.id, best.price, fill))
            qty, best.qty = qty - fill, best.qty - fill
            if best.qty == 0:
                heapq.heappop(book)
        # remainder rests on the book
        if qty:
            key = (-price, oid) if side == "BUY" else (price, oid)
            heapq.heappush(self.bids if side == "BUY" else self.asks, Order(key, oid, side, price, qty))
        return oid, trades

    def cancel(self, oid: int) -> None:
        # lazy removal on the next match
        self.cancelled.add(oid)

ob = OrderBook()
s1, _ = ob.place("SELL", 50150, 100)
s2, _ = ob.place("SELL", 50150, 50)
s3, _ = ob.place("SELL", 50200, 300)
b1, trades = ob.place("BUY", 50150, 120)
assert trades == [(b1, s1, 50150, 100), (b1, s2, 50150, 20)]     # price-time priority
ob.cancel(s2)
b2, trades = ob.place("BUY", 50300, 400)
assert trades == [(b2, s3, 50200, 300)]                          # cancelled s2 skipped
# remainder rests as a bid
assert ob.bids[0].qty == 100 and ob.bids[0].price == 50300
```

**Architecture**
```text
Clients ─► Gateways (auth, validation, rate limits)
         ─► Risk checks (enough cash/shares? position limits?)
         ─► Sequencer: stamps every order with a global sequence number
              and writes it to a replicated journal (append-only log)
         ─► Matching engine (one thread per symbol group, all in memory)
              ├─► trades + order updates ─► clients (via gateways)
              └─► market data publisher ─► subscribers (multicast)
Hot standby engine replays the same journal in lockstep.
```

**Deep dive: why single-threaded?**
Fairness requires one total order of events per symbol. With several threads matching the same book you'd need locks, and lock acquisition order would become your (non-deterministic) priority rule. One thread processing a sequenced stream is both faster (no locks, data stays in CPU caches) and deterministic. Scale comes from **partitioning by symbol**: different symbols run on different threads or machines. The LMAX retail exchange described this approach publicly (Martin Fowler's 2011 article "The LMAX Architecture"): business logic on a single thread processing around six million orders per second, fed by a lock-free ring buffer (the Disruptor).

**Deep dive: durability without a database in the hot path**
The engine doesn't write each order to a database. Instead the **sequencer's journal** is the source of truth: an order is acknowledged once it's durably appended (and replicated). Because matching is deterministic, the engine's state can always be rebuilt by replaying the journal from the last snapshot — event sourcing ([Event-driven patterns](distributed-systems.md#event-driven-patterns)). The standby replays the same journal and can take over at the exact same state; output sequence numbers let downstream systems drop duplicates after a failover.

**Deep dive: market data**
Every book change produces an event. Publish incremental updates with sequence numbers plus periodic snapshots; a subscriber that sees a gap requests a snapshot and resumes. Fan-out uses UDP multicast inside co-location data centres, and a separate tier (WebSockets, CDN-like relays) for retail apps.

**Failures**
- Matching engine crash → the standby, already replaying the journal, takes over; clients reconnect through gateways.
- Gateway crash → clients reconnect; orders already sequenced are in the journal, and clients query their order status rather than resending blindly (or resend with a client order ID, which the gateway deduplicates).
- Clock disputes → order is decided by the sequencer's numbers, never by wall-clock timestamps from different machines ([Time and ordering](distributed-systems.md#time-and-ordering)).

**Why not a database with row locks?** Every match would be a transaction touching the same few hot rows (the best price level), so throughput collapses to the lock rate and the order of lock acquisition decides who trades first. Databases are used *around* the engine — for accounts, settlement and history — fed from the journal.


## Problem: Distributed job scheduler (cron at scale)

**How often asked:** common · **Builds on:** [Isolation levels and anomalies](databases.md#isolation-levels-and-anomalies), [Consensus and leader election](distributed-systems.md#consensus-and-leader-election), [Distributed locks](distributed-systems.md#distributed-locks)

**Requirements:** schedule one-off and recurring jobs (cron expressions), millions of jobs; run each **at least once** near its time (seconds of delay OK); retries; job history; no job lost if a node dies.

**Data model**
```
jobs:      job_id | owner | cron_expr | payload | next_run_at | status | retry_policy
           | timeout   INDEX(next_run_at) WHERE status='ACTIVE'
job_runs:  run_id | job_id | scheduled_for | status | worker_id | attempt
           | started_at | finished_at | error
           UNIQUE(job_id, scheduled_for)     ← prevents duplicate runs of the same occurrence
```

**Architecture**
```
API ─► jobs DB
Scheduler nodes (partitioned: job_id hash → partition, each partition owned by one scheduler via lease)
   every second: SELECT due jobs in my partitions WHERE next_run_at <= now() LIMIT 500 FOR UPDATE SKIP LOCKED
     → INSERT job_runs (unique) → enqueue to Kafka/SQS → set next_run_at = next cron time
Workers ─► pull from queue ─► run with timeout ─► heartbeat ─► update job_runs
Watchdog ─► runs with stale heartbeats → mark failed → retry per policy
```

**Deep dives**
- **No double scheduling:** partition ownership via leases (etcd/ZooKeeper) + `SKIP LOCKED` + unique `(job_id, scheduled_for)`.
- **Worker crash mid-job:** visibility timeout / heartbeats → re-queued → **jobs must be idempotent**.
- **Very precise timing:** a time-bucketed in-memory wheel (timer wheel) for the next few minutes of jobs, loaded from the DB.
- **Thundering herd at :00:** many cron jobs at midnight → spread with jitter if the job allows; scale workers.

#### Why not a cron server?

One machine running crontab is the simplest scheduler, and it fails in two predictable ways: it's a single point of failure (the box dies, nothing runs), and it can't scale past one machine's capacity. Running the same crontab on two machines to fix the first problem creates a new one — every job runs twice. The design in this chapter is what you get when you fix both: durable job definitions in a database, claiming with `SKIP LOCKED` or leases so each occurrence runs once, and workers that scale independently.

Open-source tools built on the same ideas are worth naming: **Apache Airflow** (started at Airbnb around 2014) for scheduled data pipelines with dependencies between tasks, and **Temporal** (a 2019 fork of Uber's Cadence) for durable workflows where each step's state is persisted and retried — the "orchestrated saga" from [Distributed transactions](distributed-systems.md#distributed-transactions) as a product.


## Problem: Online code judge (LeetCode-style)

**How often asked:** occasional · **Builds on:** [Why asynchronous messaging](distributed-systems.md#why-asynchronous-messaging), [Problem: Distributed job scheduler (cron at scale)](#problem-distributed-job-scheduler-cron-at-scale), [Security](reliability-security-ops.md#security)

The interesting part isn't storing problems — it's **running untrusted code safely and fairly**, and surviving contest spikes.

**Requirements**
- Users submit code in several languages; the system compiles it, runs it against hidden test cases with time and memory limits, and returns a verdict (Accepted, Wrong Answer, Time Limit Exceeded, Runtime Error, Compile Error).
- Contests: thousands of users submit in the same minutes; a live leaderboard.
- Non-functional: user code must never reach other users' data, the network, or the host; verdicts must be consistent (the same code shouldn't pass, then fail, because a machine was busy).

**Estimates**
- Normal day: ~1M submissions/day ≈ 12/s. A big contest: 20K participants × a submission every few minutes → **hundreds per second** for an hour.
- Each run: up to ~2 s CPU per test × ~50 tests, but most stop early → plan for ~1–5 CPU-seconds per submission → a contest peak needs on the order of 1,000 cores of workers, scaled up before the contest starts.

**API**
```
POST /v1/submissions {problem_id, language, code}   → 202 {submission_id}
GET  /v1/submissions/{id}                           → {status, verdict, runtime_ms, memory_kb}
(or a WebSocket/SSE channel that pushes the verdict)
```

**Architecture**
```text
Client ─► API ─► submissions DB (status = QUEUED) ─► queue (per language/priority)
                                                      │
                Judge workers (autoscaled) ◄──────────┘
                  for each submission:
                    start a fresh sandbox (container + seccomp, gVisor, or microVM)
                    compile → run each test with limits → compare output
                    write verdict → DB, publish "submission done" event
Test data: object storage, cached on workers. Leaderboard: Redis sorted set.
```

**Deep dive: the sandbox**
Layers, from cheapest to strongest:
- **Resource limits** (cgroups): CPU time, memory, process count, output size, wall-clock timeout.
- **No network, read-only filesystem**, a non-root user, and a syscall allowlist (seccomp) — user code can't open sockets or fork-bomb.
- **Stronger isolation** when needed: gVisor (a user-space kernel that intercepts syscalls) or a lightweight VM such as Firecracker (built by AWS for Lambda), which boots in a fraction of a second, so each submission can get its own VM.
A fresh sandbox per submission means one user's leftover files or processes can never affect the next run.

**Deep dive: fair timing**
Measure **CPU time**, not wall-clock time, and don't pack too many runs onto one machine (noisy neighbours change cache behaviour). Pin each run to dedicated cores, use identical worker machine types, and rerun borderline TLE results once before reporting them.

**Deep dive: contest spikes**
The queue absorbs the burst; workers scale on queue depth, and are pre-warmed before a scheduled contest. Contest submissions get their own high-priority queue so practice traffic can't delay them. If the queue grows anyway, users see "Queued (position 240)" rather than timeouts.

**Failures**
- Worker dies mid-run → the queue message's visibility timeout expires and another worker reruns it; verdict writes are idempotent by submission ID ([Delivery semantics and ordering](distributed-systems.md#delivery-semantics-and-ordering)).
- Infinite loop or huge output → killed by limits → TLE or "Output Limit Exceeded".
- Sandbox escape attempt → defence in depth: even if one layer fails, the next (VM, no network, no credentials on the host) contains it.

**Why not run the code inside the API servers?** One malicious submission could read secrets, attack the network, or take the server down — and a CPU-heavy submission would slow every API request. Untrusted, CPU-bound work belongs in isolated, separately scaled workers behind a queue.


## Problem: Notification system

**How often asked:** very common · **Builds on:** [Delivery semantics and ordering](distributed-systems.md#delivery-semantics-and-ordering), [Failure handling patterns](distributed-systems.md#failure-handling-patterns), [Idempotency](api-design.md#idempotency)

**Requirements**
- Channels: mobile push (APNs/FCM), SMS, email, in-app.
- Triggered by services (transactional: OTP, order shipped) and campaigns (marketing to segments).
- User preferences and opt-outs; templates with localization; scheduling; per-user rate limits; delivery tracking.
- Non-functional: at-least-once, **no duplicate sends to users**, OTPs fast (seconds), campaigns to 50M users without hurting transactional traffic.

**API**
```
POST /v1/notifications
  { idempotency_key, recipient: { user_id } | { segment_id },
    type, template_id, params, channels?, priority: HIGH|NORMAL|LOW, send_at? }
  → 202 { notification_id }
GET  /v1/notifications/{id}          → status per channel
PUT  /v1/users/{id}/preferences
```

**Data model**
```
notifications:   id | idempotency_key UNIQUE | user_id | type | template_id | params
                 | priority | send_at | status
deliveries:      notification_id | channel
                 | status (QUEUED/SENT/DELIVERED/FAILED/BOUNCED) | attempts
                 | provider_msg_id | updated_at
preferences:     user_id | type | channel | enabled | quiet_hours
devices:         user_id | device_token | platform | last_seen
templates:       template_id | channel | locale | version | body
```

**Architecture**
```
Producers ─► Notification API ─► validate, dedup by idempotency_key, persist
                     │
                     ├─ send_at in future → Scheduler (DB index on send_at / Redis ZSET) ─┐
                     ▼                                                                      │
               Router: load prefs + quiet hours + per-user caps → pick channels ◄──────────┘
                     │
         Kafka topics by channel × priority (push.high, push.low, sms.high, email.low, ...)
                     │
      Channel workers ─► render template ─► provider adapter (FCM/APNs/Twilio/SES)
             │                 └─ per-provider rate limit + circuit breaker + fallback provider
             ├─ transient failure → retry topic (backoff) → DLQ after N
             └─ update deliveries
Provider webhooks (delivered/bounced/invalid token) ─► update deliveries, prune bad device tokens
Campaign service ─► segment expansion in batches ─► throttled enqueue (LOW priority)
```

**Deep dives**
- **Dedup:** unique `idempotency_key` at the API. Workers also check `deliveries` status before calling the provider (Kafka may redeliver). Some providers accept their own idempotency key.
- **Priority isolation:** separate topics and worker pools → a 50M campaign never delays an OTP.
- **Campaigns:** expand segments page by page; enqueue gradually (e.g., 50K/s) to protect providers and downstream; respect per-user caps ("max 3 marketing pushes/day").
- **Provider failures:** circuit breaker per provider; fail over SMS to a secondary vendor; honor provider rate limits.
- **User experience:** quiet hours (delay non-urgent), collapse similar notifications ("5 people liked your post"), unsubscribe links (legal requirement for email).

**Follow-ups**
- *Exactly once?* Not possible with external providers; at-least-once + dedup makes duplicates rare.
- *In-app notifications?* Stored per user (`inbox` table), delivered over WebSocket/SSE if online, fetched on open; unread count in Redis.
- *Tracking opens/clicks?* Tracking pixel / redirect links → events → analytics.

#### Where people go wrong

- **Sending inside the request.** `POST /orders` that calls the SMS provider before returning couples your checkout latency and availability to an SMS vendor. Enqueue and return.
- **One queue for everything.** A 20-million-user marketing campaign sitting in front of password-reset OTPs is a real outage pattern. Separate queues (or priorities) per notification class is the single most valuable design decision here.
- **No per-user caps.** A bug that fires the same "your order shipped" event in a loop can send a customer hundreds of messages. A per-user, per-type rate limit is a cheap safety net.
- **Ignoring provider feedback.** Invalid device tokens and hard email bounces must be removed, or deliverability (and sender reputation with email providers) degrades over time.


## Problem: Chat / messaging (WhatsApp, Slack)

**How often asked:** very common · **Builds on:** [Real-time communication](api-design.md#real-time-communication), [Wide-column (Cassandra) modeling](databases.md#wide-column-cassandra-modeling), [Choosing the shard key (most important sharding decision)](databases.md#choosing-the-shard-key-most-important-sharding-decision), [Time and ordering](distributed-systems.md#time-and-ordering)

**Requirements**
- 1:1 and group chats (≤ 500 members), text + media, delivery and read receipts, online/last-seen presence, push notifications when offline, history synced across devices.
- Non-functional: delivery < 200 ms for online users; **no message loss**; **in-order within a conversation**; highly available; E2E encryption (mention).

**Estimates**
- 500M DAU × 40 msgs = 20B/day ≈ 230K msgs/s, peak ~600K/s.
- 20B × 200 B ≈ 4 TB/day (≈ 1.5 PB/year) → horizontally scalable write-heavy store.
- 150M concurrent connections ÷ 50K/gateway ≈ 3,000 gateways.

**API**
```
WebSocket (persistent):
  → send      { client_msg_id, conversation_id, body, media_ref? }
  ← ack       { client_msg_id, message_id, seq, server_ts }
  ← message   { conversation_id, message_id, seq, sender_id, body, ts }
  → receipt   { conversation_id, up_to_seq, type: DELIVERED|READ }
  ← presence  { user_id, status, last_seen }
REST:
  GET  /v1/conversations?cursor=            (chat list with unread counts)
  GET  /v1/conversations/{id}/messages?before_seq=&limit=50
  POST /v1/conversations                    (create group)
  POST /v1/media/upload-url                 (pre-signed URL)
```

**Data model**
```
messages (Cassandra):    PK (conversation_id, bucket) | CK seq DESC
                         | message_id, sender_id, body, media_ref, ts
conversations (SQL/KV):  conversation_id | type | created_by | created_at
members:                 conversation_id | user_id | role | joined_at
user_inbox (KV):         PK user_id | CK conversation_id
                         | last_seq_seen, last_read_seq, muted, last_preview
sessions (Redis):        user_id → set of {device_id, gateway_id}
presence (Redis):        presence:{user_id} → online, TTL 60 s ; last_seen:{user_id} → ts
```
- Partition messages by conversation → a chat's history lives together, ordered by `seq`.
- `bucket` (e.g., month) caps partition size for long-lived chats.

**Architecture**
```
Device ══ WebSocket ══► Chat Gateway (stateful, holds connections)
                             │
                             ├──► Chat Service ──► Sequencer (per-conversation seq: Redis INCR / DB)
                             │          ├──► Message store (Cassandra)
                             │          ├──► Fan-out: look up members' sessions ──► target gateways
                             │          │                        (internal pub/sub or direct RPC)
                             │          └──► Push service (APNs/FCM) for offline members
                             ├──► Presence service (Redis)
                             └──► Session registry (Redis)
Media: client ─► pre-signed URL ─► S3 ─► CDN
```

**Send flow**
1. Client sends with `client_msg_id` (UUID) — used for dedup if the client retries.
2. Gateway → chat service: dedup check (`client_msg_id` seen recently? return the original ack).
3. Assign `seq` from the conversation's sequencer → write to the message store.
4. Ack the sender (single tick). **Persist before ack** = no loss.
5. Fan-out: for each member, look up sessions → push to their gateways → gateways push over WebSocket.
6. Recipient device acks → delivery receipt to the sender (double tick). Read → `last_read_seq` → read receipt.
7. Members with no live session → push notification.

**Deep dive 1: ordering**
- Per-conversation monotonic `seq` from one sequencer (Redis `INCR conv:{id}` or a conditional DB update) → total order per chat.
- Clients render by `seq`, never by device clock. Gaps in `seq` → client fetches the missing range.

**Deep dive 2: offline sync and multi-device**
- Each device stores `last_seq` per conversation. On reconnect: "give me messages with seq > X" for conversations with new activity (`user_inbox` tells which ones).
- Every device of a user is a separate session; all receive the message; read state syncs via `last_read_seq`.

**Deep dive 3: groups**
- Store the message **once** (conversation partition); fan out only *notifications/deliveries*.
- Large groups/channels (Slack, 100K members): don't push to everyone instantly — push to online members, others pull on open; batch fan-out with workers.

**Deep dive 4: presence**
- Heartbeat every 30 s → `SET presence:{u} 1 EX 60`. Missing heartbeats → offline after the TTL.
- Don't broadcast every status change to all contacts (O(contacts) per change). Send presence only to users currently viewing that chat/profile (subscription-based), or have clients poll presence lazily.

**Deep dive 5: gateway failures and scaling**
- Gateway dies → its clients reconnect (jittered backoff) to another gateway → registry updated → client syncs by `seq`. No message lost because messages were persisted before ack.
- Session registry entries carry a TTL refreshed by heartbeats so dead gateways' entries expire.
- Deploys: drain gateways gradually (tell clients to reconnect) to avoid reconnect storms.

**Follow-ups**
- *Why WebSocket?* Frequent traffic both ways (messages, typing, receipts).
- *E2E encryption?* Signal protocol: keys on devices; server stores only ciphertext → server-side search impossible; multi-device needs per-device keys.
- *Message search?* Client-side for E2E apps; otherwise async index into Elasticsearch per user/workspace.
- *Edit/delete?* New event types referencing `message_id`; clients apply them; tombstones in storage.
- *Exactly-once display?* At-least-once delivery + client dedup by `message_id`.

#### Connections per server: the WhatsApp lesson

WhatsApp famously ran on Erlang, a language and runtime built for telecom switches — lightweight processes, message passing, and the ability to keep millions of mostly-idle connections per machine. In 2012 their engineering blog described pushing a single server past **2 million concurrent TCP connections**, which is how a very small team served a huge user base. For chat design that means: connection gateways are about holding many idle sockets cheaply (event-driven I/O, small per-connection memory — see the OS chapter on I/O models in the [LLD guide](os.md#operating-systems-file-systems-io-and-ipc)), and they should do as little business logic as possible.

#### How Discord's message storage evolved

Discord's engineering blog tells one of the best storage-evolution stories:
- **2015–2017:** messages started in a single MongoDB replica set. As data grew past what fit in RAM, latency became unpredictable.
- **2017 — "How Discord Stores Billions of Messages":** they moved to **Cassandra**, partitioning messages by `(channel_id, time bucket)` — the same model as this chapter's message table. Writes became cheap and predictable.
- **2023 — "How Discord Stores Trillions of Messages":** at trillions of messages, Cassandra clusters suffered from hot partitions (a huge server announcing to everyone), compaction backlogs and garbage-collection pauses, which made on-call painful. They migrated to **ScyllaDB** (Cassandra-compatible, written in C++, no JVM GC), and put a "data services" layer written in Rust in front of the database that **coalesces concurrent requests for the same channel** into one database query — so a burst of users opening the same busy channel turns into a single read.

Notice what stayed the same: the data model barely changed across the migrations; what changed was the engine underneath and the layer that protects it from hot keys.

#### Follow-up: "now add voice and video calls"

Reuse the chat connection for **signaling** — the call invitation, accept/decline, and the WebRTC offer/answer exchange are just messages to the other user's devices (with a push notification to wake a sleeping phone). Media goes elsewhere: peer-to-peer for 1:1 calls when the network allows, through TURN relays when it doesn't, and through SFU media servers for group calls. The basics are in [Voice and video: WebRTC in five minutes](api-design.md#voice-and-video-webrtc-in-five-minutes) and the full design in [Problem: Video calling (Zoom / Google Meet)](#problem-video-calling-zoom--google-meet).


## Problem: News feed (Twitter / Instagram home timeline)

**How often asked:** very common · **Builds on:** [Redis in depth](caching-and-search.md#redis-in-depth), [Kafka internals](distributed-systems.md#kafka-internals), [Problems after sharding](databases.md#problems-after-sharding), [Pagination](api-design.md#pagination)

**Requirements**
- Post (text/media), follow/unfollow, home timeline of followed users' posts (reverse-chronological; ranked as an extension), infinite scroll.
- Non-functional: timeline p99 < 200 ms; eventual consistency OK (seconds); very read-heavy; highly available.

**Estimates**
- 300M DAU × 10 feed loads = 3B/day ≈ 35K QPS (peak ~100K).
- 150M posts/day ≈ 1.7K/s.
- Avg 200 followers → fan-out writes ≈ 1.7K × 200 = 340K feed inserts/s (heavy but parallel).
- Some accounts have 100M+ followers.

**API**
```
POST /v1/posts                 { text, media_ids[] }        → { post_id }
POST /v1/users/{id}/follow
DELETE /v1/users/{id}/follow
GET  /v1/feed?cursor=&limit=20 → { posts[], next_cursor }
```

**Data model**
```
posts (sharded by post_id):        post_id (Snowflake) | author_id | text
                                   | media_refs | created_at | deleted
user_posts (by author):            PK author_id | CK post_id DESC          (author's own timeline)
follows:                           followers(followee_id → follower_id), following(follower_id → followee_id)
feed cache (Redis):                feed:{user_id} → sorted set/list of post_ids (latest ~800)
post cache (Redis):                post:{post_id} → serialized post
```

**The core decision: fan-out on write vs on read**

| | Fan-out on write (push) | Fan-out on read (pull) |
|---|---|---|
| On post | Insert post_id into every follower's feed | Nothing |
| On feed read | Read one precomputed list | Fetch recent posts of everyone you follow and merge |
| Read latency | Very low | High (hundreds of lookups) |
| Write cost | O(followers) — celebrities = millions of writes | O(1) |
| Wasted work | Feeds of users who never log in | None |

**Hybrid (expected answer)**
- Regular authors (< ~10K followers): **push** via async fan-out workers.
- Celebrities: **pull** at read time — their recent posts are cached per celebrity and merged into the follower's feed.
- Inactive users (> 30 days): don't push; rebuild their feed with pull on next login.

**Architecture**
```
POST ─► Post service ─► posts DB + user_posts ─► Kafka "post_created"
                                                     │
                                       Fan-out workers (partitioned by author)
                                         ├─ author is celebrity? → skip push
                                         └─ for follower in active followers (paged):
                                              ZADD feed:{follower} post_id ; trim to 800

GET /feed ─► Feed service
               1. ZREVRANGE feed:{me} by cursor          (push part)
               2. + recent posts of celebrities I follow  (pull part, cached)
               3. merge by post_id (time-sortable), drop deleted/blocked
               4. hydrate: MGET post:{id} … + author profiles (cache)
               5. (optional) rank top N candidates
```

**Deep dives**
- **Store IDs, not posts, in feeds:** small fan-out writes; edits/deletes show up immediately at hydration time.
- **Pagination:** score = the post's millisecond timestamp (the Snowflake's top 41 bits), member = post_id, cursor = (score, post_id) → `ZREVRANGEBYSCORE` below the cursor, ties broken by member. Don't use the full Snowflake ID as the score: Redis scores are doubles, exact only up to 2^53, and Snowflake IDs are ~10^18, so neighbouring IDs collapse to the same score.
- **Fan-out at scale:** Kafka partitioned by author; workers page through follower lists; idempotent `ZADD` (re-running is safe).
- **Ranking:** candidate generation (feed IDs) → feature fetch → ML model scores → top 20 → diversity rules. Mention only if asked.
- **Media:** uploaded to S3 via pre-signed URLs, served via CDN; posts store media IDs.

**Failures**
- Feed cache lost → rebuild from pull path (followees' `user_posts`). The pull path must exist anyway.
- Fan-out lag → posts appear late; monitor consumer lag.

**Follow-ups**
- *New follow?* Backfill the followee's recent posts into the follower's feed asynchronously. Unfollow → filter at read time + lazy cleanup.
- *Likes/comments counts?* Separate counter service (Redis + periodic flush); don't update the post row on every like.
- *Celebrity threshold?* Dynamic (by follower count and posting rate).

#### Two companies, opposite choices

**Twitter** (described in Raffi Krikorian's 2013 talk "Timelines at Scale") went heavily **fan-out on write**: when you tweet, your tweet ID is inserted into the in-memory (Redis) timeline of each follower, so reading your home timeline is a single cheap lookup. Users with huge follower counts were the exception — their tweets were merged in at read time, which is exactly the hybrid in this chapter. The design fits Twitter because reads vastly outnumber writes and the timeline was (originally) mostly reverse-chronological.

**Facebook's News Feed** leaned the other way, toward **assembling the feed at read time** (their aggregator/"Multifeed" systems gather recent actions from your friends and pages, then rank them). The reasons: ranking needs fresh signals at read time anyway, the candidate set is large and varied (posts, likes, comments, page posts), and precomputing a ranked feed for every user on every action would be enormously wasteful.

The interview point: "push vs pull" isn't a matter of taste. It follows from your read/write ratio, how skewed follower counts are, and whether the feed is ranked at read time.

#### Variant: photo sharing (Instagram)

"Design Instagram" is this problem plus media:
- **Upload:** the client gets a pre-signed URL and uploads straight to object storage; an event triggers workers that resize to several sizes, strip EXIF metadata (it can contain GPS location), run moderation and generate a tiny placeholder; the post stores the resulting CDN URLs ([Storage: block, file, object, data lake, warehouse](databases.md#storage-block-file-object-data-lake-warehouse)).
- **Metadata:** posts sharded by user ID with IDs that encode the shard — Instagram's own approach, described in [How companies actually sharded](databases.md#how-companies-actually-sharded).
- **Likes and comments:** a counter service, not `UPDATE posts SET likes = likes + 1` on a hot row ([Problem: Distributed counter (likes, views)](#problem-distributed-counter-likes-views)); comments partitioned by post ID with cursor pagination.
- **Stories:** expire after 24 hours → storage with TTL; the "who has a new story" ring is precomputed per user, like a mini feed.

Instagram's 2011 post "What Powers Instagram" is a useful reference for technology choices: a small team ran on Django, PostgreSQL, Redis, Memcached and S3, and later sharded Postgres rather than switching databases. Well-understood tools pushed far usually beat exotic ones.


## Problem: Collaborative editor (Google Docs)

**How often asked:** common · **Builds on:** [Real-time communication](api-design.md#real-time-communication), [Multi-leader](databases.md#multi-leader), [Time and ordering](distributed-systems.md#time-and-ordering)

**Requirements:** many users edit the same document simultaneously; see each other's changes and cursors in real time; offline edits; version history; comments.

**Why naive approaches fail:** "last write wins" on the whole doc loses others' edits; locking paragraphs is a bad experience.

**Two families of solutions**
- **Operational Transformation (OT):** edits are operations (`insert 'x' at 5`). The server orders operations; when an operation was made on an older version, it's **transformed** against concurrent ones (if someone inserted 3 chars before position 5, my insert moves to 8). Needs a central server for ordering. Used by Google Docs.
- **CRDTs:** each character gets a unique, ordered ID (e.g., position identifiers between neighbors); operations commute, so any replica applying the same set of operations converges — no central ordering needed, great for offline/P2P. Costs metadata overhead. Used by Figma-style tools, Yjs/Automerge.

**Architecture**
```
Clients ══ WebSocket ══► Document session server
                         (every editor of doc X reaches the same server:
                          consistent hashing on doc_id)
                              ├─ in-memory doc state + pending ops
                              ├─ op log append (durable: Kafka/DB) ─► periodic snapshots (S3/DB)
                              └─ broadcast transformed ops + cursors to other clients
Load doc = latest snapshot + ops after it.  Version history = snapshots + op log.
```
- Cursors/presence are ephemeral (memory only).
- Session server failure → another server loads snapshot + op log and clients reconnect.
- Permissions checked on connect and per op; comments stored separately anchored to text ranges (anchors adjusted like ops).

#### Why Figma didn't copy Google Docs

Google Docs uses operational transformation, which grew out of research systems like Jupiter and was used in Google Wave before Docs. OT is powerful but notoriously hard to get right: every pair of operation types needs a correct transform function, and subtle bugs corrupt documents.

When Figma built multiplayer editing, their 2019 post "How Figma's multiplayer technology works" explains a different choice. A design file isn't a long text string — it's a tree of objects with properties (position, colour, text). So they used a **server-authoritative** model inspired by CRDTs: each property change is last-writer-wins per (object, property), the server orders changes, and clients apply them optimistically and reconcile. That's much simpler than general OT or full CRDTs, and good enough because two people rarely edit the same property of the same object at the same instant — and when they do, "last one wins" is acceptable.

The practical rule: pick the simplest conflict model your data can tolerate. Text needs OT or a text CRDT (Yjs, Automerge); independent properties often need only per-field last-writer-wins.


## Problem: Metrics, logging, and monitoring system

**How often asked:** common · **Builds on:** [Time-series and columnar](databases.md#time-series-and-columnar), [Kafka internals](distributed-systems.md#kafka-internals), [Stream processing](distributed-systems.md#stream-processing)

**Requirements:** collect metrics (CPU, latency, business counters) and logs from 100K hosts; dashboards; alerting; query recent data fast; retain long-term cheaply.

**Metrics pipeline**
```
Agents (batch, compress) ─► Collectors ─► Kafka ─► TSDB writers
    ─► Time-series DB (sharded by series)
                                                         └─► Downsampler (1 s → 1 min → 1 h)
Query service ◄─ Grafana dashboards ; Alert evaluator (rules every 30 s)
    ─► dedup/grouping ─► PagerDuty/Slack
```
- Series = metric name + tags. **Cardinality** (unique tag combinations) is the main scaling risk — see the worked example below.
- Compression: delta-of-delta timestamps, XOR-encoded floats (Gorilla) → ~1.4 bytes per point.
- Retention tiers: raw for 15 days, 1-min rollups for 90 days, 1-h rollups for years.
- Pull (Prometheus scrapes targets) vs push (agents send) — pull is simple for discovery-driven environments; push suits short-lived jobs.

**Logs pipeline**
```
Apps (structured JSON) ─► agent (Fluent Bit/Vector) ─► Kafka ─► indexer
    ─► hot store (OpenSearch / ClickHouse / Loki) ─► S3 cold
```
- Full-text indexing everything is expensive → index only labels/fields (Loki) or columnar storage (ClickHouse) for cost.
- Sampling for debug logs; PII scrubbing at the agent.

**Alerting:** evaluate rules; avoid flapping (require N consecutive breaches); group related alerts; silence during maintenance; alert on SLO burn rate.

#### How time-series storage got so compact

Facebook's "Gorilla" paper (VLDB 2015) described an in-memory time-series database for their monitoring data. Its key trick is compression that exploits how metrics behave: timestamps arrive at nearly fixed intervals, so storing the **difference of differences** usually takes a bit or two; values change slowly, so XOR-ing each value with the previous one leaves mostly zeros. They reported averaging well under two bytes per data point instead of sixteen. Prometheus and many other TSDBs adopted the same encoding ideas.

#### The cardinality trap, concretely

A metric `http_requests_total` with labels `{service, route, status}` might produce a few thousand series. Add `user_id` as a label and it becomes millions — each with its own index entry and memory footprint — and the monitoring system that's supposed to warn you about outages falls over itself. Rule: labels are for dimensions you **aggregate by** (route, status, region); identifiers you **search for** (user, request, order) belong in logs and traces.

#### Why Loki indexes so little

Grafana Loki (2018) took the opposite approach to full-text log indexing: index only a few labels (service, environment, pod) and store the log lines compressed in object storage, then grep through the relevant chunks at query time. Queries are slower than a full-text index, but storage and ingestion costs drop dramatically — a sensible trade for logs that are mostly written and rarely read.


## Problem: Ad click aggregation

**How often asked:** common · **Builds on:** [Stream processing](distributed-systems.md#stream-processing), [Delivery semantics and ordering](distributed-systems.md#delivery-semantics-and-ordering), [OLTP vs OLAP](databases.md#oltp-vs-olap)

**Requirements**
- Record every click on an ad, and report clicks per ad per minute — for advertiser dashboards (near real time) and for **billing** (must be exact).
- Queries: "clicks for ad X between T1 and T2", "top 100 ads in the last hour".
- Non-functional: billions of clicks/day; dashboard freshness within a few minutes; billing numbers exactly right (no double-counting, no loss); click redirect must stay fast.

**Estimates**
- 1B clicks/day ≈ 12K/s average, ~50K/s at peak.
- Raw event ~200 B → 200 GB/day of raw clicks; kept for reconciliation and audits.
- Aggregates: 1M active ads × 1,440 minutes/day = 1.4B rows/day if stored per minute → roll up to hourly/daily for older data.

**Click flow and API**
```text
User clicks ad → GET /click?ad=42&imp=<impression id>  ─► Click service
    1. log the event (async, to Kafka)        2. 302 redirect to the advertiser's page
```
The redirect must not wait for anything except writing to a local buffer or Kafka.

**Data**
```
raw clicks (Kafka topic, then S3/Parquet): click_id | ad_id | impression_id
    | user/device | ts | ip | ua
aggregates (OLAP: ClickHouse/Druid/Pinot): ad_id | minute | clicks | unique_users (HLL) | …
```

**Architecture**
```text
Click service ─► Kafka "clicks" (partitioned by ad_id) ─┬─► Stream job (Flink):
                                                        │     dedup by click_id → filter bots
                                                        │     → 1-min tumbling windows per ad_id
                                                        │     → upsert into OLAP store
                                                        └─► Archiver ─► S3 (raw, immutable)
Nightly batch job (Spark) over S3 ─► recompute exact daily totals ─► billing tables
Dashboards ─► Query service ─► OLAP store
```

**Deep dive: exactly-once counting**
- Duplicates come from client retries and from at-least-once delivery. Every click carries a `click_id`; the stream job keeps recently seen IDs in its state store (with a TTL longer than any retry window) and drops repeats.
- The stream job checkpoints its state and Kafka offsets together; after a crash it resumes from the checkpoint, so counts aren't doubled.
- Writes to the OLAP store are **upserts keyed by (ad_id, minute)** — replaying a window rewrites the same row instead of adding to it.

**Deep dive: late events**
Mobile clicks can arrive minutes late. Use **event time** with a watermark (e.g., 2 minutes of allowed lateness): windows are emitted when the watermark passes, and events later than that go to a side output that updates the aggregate row again (an upsert, so it's safe). Billing uses the nightly batch, which sees everything.

**Deep dive: hot ads**
A viral ad sends a huge share of clicks to one Kafka partition and one stream task. Salt the key (`ad_id#0…ad_id#9`), aggregate per salted key, then sum the ten partial counts in a second step.

**Why not just `UPDATE ads SET clicks = clicks + 1`?** At 50K writes/s concentrated on popular rows, a relational database spends its life on row-lock contention, and you lose the raw events you need for audits and fraud investigations. Keeping an immutable event log and deriving counts from it is what makes the numbers reproducible.

**Fraud and bots:** filter before billing — repeated clicks from one device/IP, data-center IP ranges, impossible click rates. Advertisers dispute bills, so keep the raw evidence.

**Failures**
- Stream job down → Kafka retains events; the job catches up from its checkpoint; dashboards are briefly stale.
- OLAP store down → the stream job retries writes; nothing is lost because Kafka and S3 hold the raw data.
- Wrong logic deployed → fix it and **replay** from Kafka (or from S3 for older data) into a fresh table.

#### Lambda or Kappa?

The batch + streaming design here is the **Lambda architecture** (named by Nathan Marz): a fast streaming path for fresh approximate numbers, and a batch path that recomputes exact numbers from raw data. Its downside is maintaining the same logic twice. Jay Kreps' 2014 essay "Questioning the Lambda Architecture" proposed **Kappa**: keep the raw events in a durable log (Kafka) and, when you need to recompute, replay the log through a new version of the streaming job. Modern stream processors with exactly-once state (Flink checkpoints) made Kappa practical for many teams — but billing-grade systems often keep a batch reconciliation anyway, because money tolerates zero drift.


## Problem: Distributed message queue (design Kafka)

**How often asked:** occasional · **Builds on:** [Kafka internals](distributed-systems.md#kafka-internals), [Leader-follower (primary-replica)](databases.md#leader-follower-primary-replica), [Consensus and leader election](distributed-systems.md#consensus-and-leader-election)

**Requirements**
- Producers append messages to named topics; many independent consumer groups read them, each at its own pace, and can replay from an earlier point.
- Ordering per key; durability (no acknowledged message lost if a machine dies); retention by time or size.
- Non-functional: very high throughput (millions of messages/s per cluster), low latency (ms), horizontal scaling by adding machines.

**Estimates (to size partitions)**
- Target: 1M messages/s × 1 KB = ~1 GB/s into the cluster; with replication factor 3, ~3 GB/s of disk writes across brokers.
- One partition is consumed by one consumer per group. If a consumer can process ~10K messages/s, you need at least 1M / 10K = **100 partitions** for that topic — plus headroom for growth, because increasing partitions later changes which partition each key maps to.
- 7 days of retention: 1 GB/s × 604,800 s × 3 replicas ≈ 1.8 PB of disk.

**Core design: a partitioned, replicated log**
```text
Topic "orders" → partitions 0..99; each partition = append-only log on disk,
split into segment files (e.g., 1 GB each) plus a sparse offset index.

Partition 7:  [segment 0 (offsets 0–1.2M)] [segment 1 (1.2M–2.4M)] [active segment …]
              old segments are deleted (or compacted) whole → retention is cheap
```
- **Why it's fast:** appends and sequential reads (disks and SSDs love them), the OS page cache serves recent data from memory, producers batch and compress, and data is sent from disk to network without copying through the application (zero-copy).
- **Consumers pull** and track their own offset per partition → slow consumers don't slow anyone else; replay is "set offset back".

**Replication and the in-sync set**
```text
Partition 7: leader on broker 2, followers on brokers 5 and 8
producer ──► leader appends at offset 1000
followers fetch from the leader (like consumers) and append
ISR (in-sync replicas) = replicas caught up within a time limit, e.g. {2, 5, 8}
with acks=all: the write is acknowledged once every ISR member has it
high watermark = highest offset copied to all ISR → consumers can only read up to it
```

**Walking through a leader failure**
1. Broker 2 dies. Offsets up to the high watermark exist on 5 and 8.
2. The controller (a Raft quorum — KRaft) picks a new leader **from the ISR**, say broker 5.
3. Producers and consumers refresh metadata and talk to broker 5. Anything broker 2 had written above the high watermark was never acknowledged with `acks=all`, so no acknowledged message is lost.
4. With `min.insync.replicas=2`, if two of three replicas are down, the partition **refuses writes** rather than accepting data it can't protect — Kafka choosing consistency over availability.
5. `unclean.leader.election` (allowing a non-ISR replica to lead) trades data loss for availability — off by default.

**Delivery guarantees**
- Producer retries can duplicate → **idempotent producer** (producer ID + sequence number per partition; the broker drops repeats).
- Consumers commit offsets after processing → at-least-once; transactions can atomically write output and commit offsets (exactly-once within Kafka).

**What the classic consumer-group design doesn't do:** per-message acks and redelivery timers (queue semantics like SQS/RabbitMQ), message priorities, or delayed delivery. Kafka 4.x share groups (KIP-932, "Queues for Kafka") add queue-style per-record acks and redelivery on top of the same log; priorities and delays are still built with extra topics.

**Failures to mention**
- Hot partition (one key gets most traffic) → better key choice or salting.
- Consumer lag growing → more consumers (up to the partition count) or faster processing.
- Disk full → retention by size, tiered storage (older segments in object storage).

#### Why a log, and not a queue?

Kafka was built at LinkedIn (open-sourced in 2011) because they had many systems that each needed the same streams of events — page views, profile updates, database changes — and point-to-point queues between every pair didn't scale. Jay Kreps' 2013 essay "The Log: What every software engineer should know about real-time data's unifying abstraction" makes the argument: an append-only, ordered, replayable log is the one structure every consumer can read independently, at its own pace, and replay when its logic changes. Deleting messages on consumption (as a queue does) throws that away.

#### Kafka removing ZooKeeper

Kafka originally stored cluster metadata (which broker leads which partition, topic configs) in ZooKeeper. As clusters grew, that became an operational burden and a scaling limit on partition counts. KIP-500 replaced it with **KRaft**, a Raft-based metadata quorum inside Kafka itself; KRaft became production-ready in the 3.x series, and Kafka 4.0 (2025) removed ZooKeeper mode entirely. It's a nice example of "use a coordination service" evolving into "embed consensus" once a system is big enough.


## Problem: Video streaming (YouTube / Netflix)

**How often asked:** very common · **Builds on:** [CDN and edge](networking.md#cdn-and-edge), [Storage: block, file, object, data lake, warehouse](databases.md#storage-block-file-object-data-lake-warehouse), [Why asynchronous messaging](distributed-systems.md#why-asynchronous-messaging)

**Requirements**
- Upload videos (up to several GB), process into multiple resolutions/codecs, stream with adaptive bitrate on any device, metadata/search, view counts, resume playback.
- Non-functional: smooth playback worldwide (low startup time, minimal rebuffering), uploads processed in minutes, durable storage, cost-efficient.

**Estimates**
- 500K uploads/day × 500 MB = 250 TB/day raw; transcoded renditions add ~1–2× → storage is the main cost.
- 1B views/day × avg 10 min × ~3 Mbps ≈ **~225 PB/day of egress (~20 Tbps on average, more at peak)** → CDN must serve > 95%.

**API**
```
POST /v1/videos                      { title, description, size, content_type }
                                     → { video_id, upload: multipart pre-signed URLs }
POST /v1/videos/{id}/complete        (client finished uploading parts)
GET  /v1/videos/{id}                 → metadata + manifest URL + status
GET  /v1/videos/{id}/manifest.m3u8   (via CDN)
POST /v1/videos/{id}/progress        { position_sec }
```

**Data model**
```
videos (SQL, sharded by video_id): video_id | owner_id | title | description
                                   | status (UPLOADING/PROCESSING/READY/FAILED)
                                   | duration | created_at
renditions:   video_id | resolution | codec | bitrate | manifest_path
watch_progress (KV): (user_id, video_id) → position, updated_at
view_counts (counter service): video_id → count
Object storage: raw/{video_id}/source ; processed/{video_id}/{rendition}/segment_00042.m4s
```

**Upload + processing pipeline**
```
Client ─► Upload API: create row (UPLOADING), return multipart pre-signed URLs
Client ─► S3 raw bucket (parallel parts, resumable)
Complete ─► Kafka "video_uploaded"
          ─► Orchestrator (workflow engine, DAG per video):
               1. validate + probe (ffprobe)
               2. split into chunks (GOP-aligned, e.g., 10 s)
               3. fan-out: transcode each chunk × each rendition (240p … 4K; H.264/VP9/AV1)  ← worker fleet
               4. package into HLS/DASH segments + manifests
               5. thumbnails, captions (speech-to-text), content moderation
               6. update status READY → notify uploader
Processed ─► S3 processed bucket ─► CDN (origin shield in front)
```
- Chunk-level parallelism: a 1-hour video transcodes in minutes across many workers; a failed chunk retries alone.
- Tasks idempotent by `(video_id, chunk, rendition)` output path.
- Priority queues: popular creators / short videos first.

**Playback**
- **Adaptive bitrate (ABR):** the master manifest lists renditions; each rendition is a sequence of 2–6 s segments. The player measures throughput and buffer level and picks the next segment's quality → no stalls on a slow network.
- Player → CDN edge (cache hit for popular videos) → regional cache → origin (S3) on miss.
- **Netflix-style Open Connect:** CDN boxes inside ISPs, pre-filled overnight with predicted popular content.
- Startup time: small first segments, low initial bitrate, prefetch the manifest.

**View counts**
- Don't `UPDATE videos SET views = views + 1` per view (hot rows).
- Player sends view events → Kafka → stream aggregation (per video per minute) → batch increments to the counter store; Redis for near-real-time display. Dedup/bot filtering in the stream job.

**Follow-ups**
- *Resumable upload?* Multipart: re-upload only missing parts; client keeps the upload ID.
- *Cost?* Encode long-tail videos in fewer renditions/on demand; newer codecs (AV1) for popular content (more CPU once, less bandwidth forever); cold storage for originals.
- *Live streaming?* Ingest (RTMP/SRT) → real-time transcoder → short segments (1–2 s, low-latency HLS) → CDN; 2–10 s latency; DVR window stored for replay.
- *Copyright?* Fingerprint audio/video during processing and match against a reference DB.

#### Why adaptive streaming beat "just download the MP4"

Early web video was a single file downloaded progressively. One bitrate can't serve both a phone on a weak 3G signal and a 4K TV on fibre, and switching quality meant restarting playback. Apple's **HLS** (2009) and the later **MPEG-DASH** standard split video into short segments at several bitrates, described by a manifest, so the player can switch quality at every segment boundary — over plain HTTP, which means ordinary CDNs and caches work. That last property is why it won: video became just files on a CDN.

#### What Netflix did differently

- **Its own CDN.** Netflix's Open Connect program (launched in 2012) places Netflix-owned cache servers inside ISPs' networks and at internet exchanges, pre-filled during off-peak hours with what each region is predicted to watch. Most Netflix traffic never crosses the wider internet.
- **Per-title encoding (2015).** Instead of one bitrate ladder for every title, Netflix analyses each title's complexity: a simple animated show looks great at bitrates that would make an action movie blocky. Choosing the ladder per title saved bandwidth while improving quality — and they later went further, optimizing per scene ("shot-based" encoding).

Both are good answers to "how would you reduce cost at 10× scale": move bytes closer to users, and spend bits only where the eye notices.


## Problem: Video calling (Zoom / Google Meet)

**How often asked:** occasional · **Builds on:** [Voice and video: WebRTC in five minutes](api-design.md#voice-and-video-webrtc-in-five-minutes), [Networking fundamentals](networking.md#networking-fundamentals), [Problem: Chat / messaging (WhatsApp, Slack)](#problem-chat--messaging-whatsapp-slack)

Unlike video streaming, a call is **live in both directions**: there's no time to buffer, so a frame that arrives 400 ms late is useless. That one fact drives every choice — UDP instead of TCP, servers close to users, and forwarding instead of re-encoding.

**Requirements**
- 1:1 and group calls (up to ~100 video participants, more as view-only), screen sharing, mute, chat, recording.
- Non-functional: mouth-to-ear latency under ~150–300 ms, adapts to bad networks, works behind corporate firewalls, a server failure drops a call briefly at most.

**Estimates**
- 1M concurrent meetings × 5 participants = 5M participants.
- Upload per participant: ~1.5 Mbps for 720p video. With simulcast (low/mid/high copies) ~2.5 Mbps.
- A 5-person meeting through a forwarding server: each participant receives 4 streams → server egress ≈ 5 × 4 × 1.5 Mbps = **30 Mbps per meeting** → 30 Tbps across 1M meetings. Bandwidth, not CPU, is the dominant cost — which is why receivers get lower-quality copies for small tiles.

**Architecture**
```text
Client ── WebSocket ──► Signaling service (join, offers/answers, ICE candidates,
                         mute state, who's in the meeting)
   │                        └─ meeting state in Redis; assigns an SFU
   │
   └── UDP (SRTP) ──► SFU media server in the nearest region
                       ├─ forwards each participant's stream to the others,
                       │  choosing a simulcast layer per receiver
                       ├─ cascades to SFUs in other regions for global meetings
                       └─ recorder bot (joins like a participant) ─► object storage
STUN servers: tell clients their public address.
TURN servers: relay media when direct UDP is blocked (TCP/443 fallback).
```

**Deep dive: why an SFU (selective forwarding unit)?**
- **Peer-to-peer mesh** needs each client to upload a copy of its video to every other participant — fine for 1:1 calls (which often stay peer-to-peer), impossible for 10 people on home upload speeds.
- **MCU** (mixing server) decodes everyone and encodes one combined video per receiver → least client bandwidth, but enormous server CPU and an extra encode delay.
- **SFU** receives one stream per sender and forwards packets without decoding — cheap CPU, low latency, and with **simulcast** it can send a high layer to whoever is pinned and low layers for thumbnails.

**Deep dive: bad networks**
Receivers report packet loss and delay; the SFU switches them to a lower simulcast layer, and senders lower bitrate (congestion control). Audio gets priority over video — a call with frozen video is usable; one with broken audio isn't. Lost packets are concealed or re-requested once (NACK), never retransmitted repeatedly like TCP.

**Deep dive: placement**
Assign each meeting to an SFU near most of its participants; participants far away connect to a nearby SFU that **cascades** to the meeting's main one, so each long-distance hop carries one copy of each stream instead of one per viewer.

**Failures**
- SFU crash → clients detect the media timeout, ask signaling for a new SFU, and re-join in a few seconds; meeting state in Redis survives.
- Signaling instance crash → WebSocket reconnects to another instance; media keeps flowing meanwhile.
- UDP blocked → TURN over TCP/443, slower but works.

**Why not just use the chat system?** Chat is store-and-forward: messages must not be lost, ordering matters, a second of delay is fine. Media is the opposite: losing a packet is fine, delay is not. Signaling (who joined, mute state) does look like chat and reuses the same WebSocket infrastructure.


## Problem: File storage & sync (Dropbox / Google Drive)

**How often asked:** common · **Builds on:** [Storage: block, file, object, data lake, warehouse](databases.md#storage-block-file-object-data-lake-warehouse), [Multi-leader](databases.md#multi-leader), [Real-time communication](api-design.md#real-time-communication)

**Requirements:** upload/download files, sync across devices, share with others, version history, offline edits. Non-functional: never lose data, efficient bandwidth for small edits to big files, strong consistency for metadata.

**Estimates:** 50M DAU; average 2 GB per user stored → 100 PB → object storage. Metadata: billions of file rows → sharded SQL.

**Key design: chunking + content addressing**
- Split files into ~4 MB chunks; hash each (SHA-256). A file version = ordered list of chunk hashes.
- Upload only chunks the server doesn't already have (**dedup**) → editing a 1 GB file uploads only changed chunks (**delta sync**). Content-defined chunking (rolling hash) keeps chunk boundaries stable when bytes are inserted.

**Data model**
```
files:          file_id | owner_id | parent_id | name | is_folder | latest_version
                | deleted   (sharded by owner/namespace)
file_versions:  file_id | version | chunk_hashes[] | size | modified_by | created_at
chunks:         chunk_hash (PK) | s3_key | size | ref_count
shares:         file_id | user_id | permission
journal:        namespace_id | seq | change (for sync cursors)
```

**Architecture**
```
Client (watcher + local DB of chunk hashes)
   ├─► Metadata service (SQL) ─► journal (per-namespace seq)
   ├─► Block service: "which of these hashes are missing?" → pre-signed URLs ─► S3
   └─► Notification service (long poll / WebSocket): "namespace changed, cursor X"
```

**Sync flow:** client edits → computes chunk hashes → asks which are missing → uploads them → commits a new version with `expected_parent_version` (optimistic concurrency) → journal entry → other devices notified → they fetch the journal since their cursor → download missing chunks.

**Conflicts:** two devices commit on the same parent version → second commit fails → client saves a "conflicted copy". (Google Docs-style real-time merging is a different problem — [Problem: Collaborative editor (Google Docs)](#problem-collaborative-editor-google-docs).)

**Follow-ups:** sharing permissions inherited from folders · version retention (keep 30 days) · garbage-collect unreferenced chunks (ref counts + delayed delete) · large-folder listing pagination.

#### Leaving S3: Dropbox's Magic Pocket

Dropbox originally stored file contents in Amazon S3, with metadata in their own systems. In 2016 they announced they had moved the vast majority of user data — hundreds of petabytes — into **Magic Pocket**, their own block storage system, built because at that scale owning the hardware and the software was cheaper and gave them more control over performance. It's a good example of the build-vs-buy curve: object storage from a cloud provider is the right default until storage *is* your product and your scale is enormous.

#### Rewriting the sync engine

The client-side sync engine is the hardest part of this product — files can change on several devices, offline, at the same time. Dropbox later rewrote its desktop sync engine (the project they wrote about as "Nucleus", around 2020) in Rust, with a much stricter data model of the three trees involved (remote state, local disk state, and the last-synced state) so that every conflict case is handled explicitly. The lesson for interviews: say that sync is a **state reconciliation** problem between three views, not just "upload changed chunks".


## Problem: Typeahead / search autocomplete

**How often asked:** very common · **Builds on:** [Autocomplete approaches](caching-and-search.md#autocomplete-approaches), [Where caches live](caching-and-search.md#where-caches-live), [CDN and edge](networking.md#cdn-and-edge)

**Requirements**
- As the user types, return the top 5–10 completions for the prefix, ranked by popularity (optionally personalized, localized, trending).
- Non-functional: end-to-end < 100 ms (server < 20 ms); very high QPS; suggestions can be minutes/hours stale; filter offensive terms.

**Estimates**
- 100M DAU × 10 searches × ~8 keystrokes (after debounce) = 8B requests/day ≈ 90K QPS avg, 250K peak.
- Popular queries: ~10M distinct after filtering × 30 B ≈ 300 MB + trie overhead → a few GB per serving node — fits in memory.

**API**
```
GET /v1/suggest?q=iph&locale=en-IN&limit=8  → ["iphone 15", "iphone 15 pro", ...]
```

**Approach A: trie with precomputed top-K**
- Each node stores the **top-K completions** for its prefix → lookup is O(length of prefix), no subtree traversal.
- Built offline: query logs → aggregate counts with time decay (recent weighs more) → filter (blocklist, min count) → build the trie → serialize → ship snapshot to serving nodes (blue-green swap).
- Sharding: by prefix range (balanced by traffic, not alphabet) or replicate the whole trie if it fits (simplest).

**Approach B: search engine**
- Elasticsearch completion suggester (in-memory FST) or edge n-gram index on a `suggestions` index with a popularity field.
- Better when you need filters (category, locale), fuzzy matching (typos), or frequent updates.

**Architecture**
```
Client: debounce 100–150 ms, cache prefix results locally, cancel stale requests
   ─► CDN/edge cache (short prefixes are extremely hot; cache 1–5 min)
   ─► Suggest service (in-memory trie snapshot) + Redis cache (prefix → results)
Offline:  search logs ─► Kafka ─► aggregator (hourly/daily counts, decay)
    ─► trie builder ─► snapshot store (S3) ─► serving nodes
Real-time: Kafka ─► stream job (Count-Min Sketch per window) ─► trending boosts merged at query time
```

**Deep dives**
- **Trending:** batch trie updates hourly/daily; a real-time trending service detects spikes (count in the last 10 min vs baseline) and injects them.
- **Personalization:** merge global top-K with the user's recent searches (client-side or a small per-user store), re-rank.
- **Typos:** fuzzy matching (edit distance ≤ 1–2), or a spell-correction step before lookup.
- **Short prefixes** (1–2 chars) → precompute and serve from CDN/browser cache.

**Follow-ups**
- *How do you update the trie without downtime?* Build a new snapshot; load it in the background; atomically swap the pointer.
- *Multi-language?* Separate tries per locale; Unicode normalization.

#### Why not query the database (or Elasticsearch) on every keystroke?

`WHERE query LIKE 'iph%' ORDER BY popularity LIMIT 10` works for a demo. At hundreds of thousands of requests per second it means scanning and sorting matching rows for every keystroke — and short prefixes match enormous numbers of rows. The trie-with-top-K design moves all that work offline: ranking happens once when the trie is built, and each request is a handful of memory lookups. Elasticsearch's completion suggester takes the same approach internally (an in-memory automaton built at index time), which is why it's much faster than a prefix query on a normal field.


## Problem: Web crawler

**How often asked:** common · **Builds on:** [Why asynchronous messaging](distributed-systems.md#why-asynchronous-messaging), [DNS](networking.md#dns), [Storage: block, file, object, data lake, warehouse](databases.md#storage-block-file-object-data-lake-warehouse)

**Requirements:** crawl billions of pages, keep them fresh, be polite to websites, avoid duplicates and traps; store pages for indexing.

**Estimates:** 1B pages/month ≈ 400 pages/s; 500 KB avg → 500 TB/month raw (compressed less).

**Architecture**
```
Seed URLs ─► URL Frontier ─► Fetchers ─► DNS resolver (cached) ─► HTTP fetch (robots.txt checked)
                ▲                              │
                │                              ▼
          URL filter/dedup ◄── Link extractor ◄── Parser
              ─► Content dedup (hash / SimHash) ─► Page store (S3) ─► Indexer
```

**URL frontier (the heart)**
- **Prioritization:** front queues by priority (PageRank-ish importance, change frequency).
- **Politeness:** back queues **one per host**; each host has a "next allowed fetch time" (crawl delay, robots.txt). A heap picks the host whose time has come.
- Persist the frontier (disk-backed queues) — it's huge.

**Dedup**
- URL seen? normalize (lowercase host, remove fragments, sort params) → check a Bloom filter + a persistent store.
- Content seen? exact hash; near-duplicates via SimHash (Hamming distance).

**Distribution:** partition by **hostname hash** → each crawler node owns a set of hosts → politeness stays local, no cross-node coordination.

**Traps & safety:** max URL length/depth, detect infinite calendars, per-host page caps, content-type checks, timeouts, limit response size.

**Freshness:** re-crawl schedule based on observed change rate (news sites hourly, static pages monthly); conditional GETs (`If-Modified-Since`, ETag).

#### The frontier design comes from Mercator

The two-level frontier in this chapter — front queues for priority, back queues one per host for politeness — was described in the **Mercator** crawler paper (Heydon and Najork, 1999), and it's still the standard way to explain crawler scheduling. Google's original 1998 paper ("The Anatomy of a Large-Scale Hypertextual Web Search Engine") is also worth skimming for how simple the first version was.

Politeness has a formal basis too: `robots.txt` started as an informal convention in 1994 and was finally standardized as RFC 9309 in 2022. Respecting it (and a per-host crawl delay) isn't just etiquette — impolite crawlers get IP-blocked, which ends the crawl.


## Problem: Distributed counter (likes, views)

**How often asked:** common, usually inside another problem ("how do you count likes on a viral post?") · **Builds on:** [Redis in depth](caching-and-search.md#redis-in-depth), [HyperLogLog — count unique items in ~12 KB](caching-and-search.md#hyperloglog--count-unique-items-in-12-kb), [Multi-leader](databases.md#multi-leader)

`UPDATE posts SET likes = likes + 1 WHERE id = 42` works until one post goes viral. Then thousands of writes per second hit **one row**, each waiting for the previous one's lock, and the database's write rate on that row becomes your ceiling. Counting at scale is about spreading those writes out — and deciding how exact the number really has to be.

**First, separate two questions**
- "Did *I* like this post?" must be exact and per user → a `likes(user_id, post_id)` row with a unique key. Liking twice is a no-op; unliking deletes the row.
- "How many likes does it have?" can be slightly behind or approximate → a counter maintained separately.

**Approaches, from simplest**

| Approach | How | Good for | Cost |
|---|---|---|---|
| Single counter in Redis | `INCR post:42:likes` | Up to ~100K increments/s on one key | One shard's limit; one key can still be hot |
| Sharded counter | N sub-counters `likes:42:0..N-1`; write a random one; read = sum of N | Very hot keys | N reads per count (cache the sum for a second) |
| Buffer and flush | Each app server counts in memory, flushes `+delta` every second | Views, impressions | Lose up to a second of counts if a server dies |
| Event log + aggregation | Each like is an event in Kafka; a stream job sums per post | Exact, auditable totals; analytics | Seconds of delay |
| HyperLogLog | Unique viewers per post in ~12 KB, ~1% error | "Unique views" | Approximate only |

```python
import random
from threading import Lock, Thread

class ShardedCounter:
    """N sub-counters, each with its own lock: concurrent increments rarely collide."""
    def __init__(self, shards: int = 8):
        self._counts = [0] * shards
        self._locks = [Lock() for _ in range(shards)]

    def incr(self, n: int = 1) -> None:
        i = random.randrange(len(self._counts))
        with self._locks[i]:
            self._counts[i] += n

    def value(self) -> int:
        # a read may be a moment behind, never wrong once quiet
        return sum(self._counts)

likes = ShardedCounter()
threads = [Thread(target=lambda: [likes.incr() for _ in range(1000)]) for _ in range(8)]
for t in threads: t.start()
for t in threads: t.join()
assert likes.value() == 8000
```

**Multi-region: counters that merge**
If users in two regions like the same post and each region accepts writes, you need counts that merge without conflicts. A **G-counter** (a CRDT) keeps one count per region; merging takes the max per region; the value is the sum. Supporting unlikes needs two of them (a **PN-counter**: increments minus decrements).

```python
def merge(a: dict, b: dict) -> dict:
    return {r: max(a.get(r, 0), b.get(r, 0)) for r in a.keys() | b.keys()}

def pn_value(inc: dict, dec: dict) -> int:
    return sum(inc.values()) - sum(dec.values())

# (increments, decrements) as seen in India
india = ({"in": 5, "us": 0}, {"in": 1})
# the US replica is behind on India's counts
us    = ({"in": 3, "us": 4}, {"in": 0, "us": 2})
inc, dec = merge(india[0], us[0]), merge(india[1], us[1])
assert inc == {"in": 5, "us": 4} and pn_value(inc, dec) == 6   # 9 likes − 3 unlikes
# merging again changes nothing
assert merge(inc, india[0]) == inc
```

**Design for "likes on a social network"**
```text
like/unlike ─► Like service ─► likes table (user_id, post_id) unique   ← source of truth
                     └─► Kafka "like-events" ─► counter job ─► Redis sharded counters
                                                       └─► periodic write-back to posts.like_count
read count ─► Redis (sum of shards, cached ~1 s) ─► fallback: posts.like_count
```
The table answers "did I like it?" exactly; the counter is eventually consistent, and can always be rebuilt from the table or the event log.

**Why exactness is negotiable:** YouTube's view counter famously used to pause at around 301 views on new videos while views were verified as genuine, and the platform changed that system in 2015 to show counts updating more frequently. Counts that drive money (ad billing) get the exact, event-log path ([Problem: Ad click aggregation](#problem-ad-click-aggregation)); counts shown on screen can lag.


## Problem: Leaderboard, top-K, trending

**How often asked:** common · **Builds on:** [Redis in depth](caching-and-search.md#redis-in-depth), [Stream processing](distributed-systems.md#stream-processing)

**Exact leaderboard (game, contest)**
- Redis sorted set: `ZINCRBY lb:{game} points user` · top 10: `ZREVRANGE lb 0 9 WITHSCORES` · my rank: `ZREVRANK lb user` · neighbors: range around my rank. All O(log n).
- 100M players → shard by score ranges or by user hash; top-K = merge per-shard top-K; exact global rank with user-hash sharding needs counts from every shard (approximate with score histograms).
- Persistence: scores in a DB; the sorted set rebuilds from it.
- Time-based boards (daily/weekly) → one key per period, TTL.

**Top-K heavy hitters in a stream (trending hashtags, top products)**
- Kafka → stream processor partitioned by item → per-window counts.
- Memory-bounded approximate version: **Count-Min Sketch** for counts + **min-heap of size K** for candidates per window; merge windows (e.g., last 60 one-minute windows) for "last hour".
- Exact version: MapReduce/Spark batch (count per item → top-K per partition → merge) for daily reports.
- **Trending ≠ most popular:** compare current rate vs baseline (z-score / ratio) so always-popular items don't dominate.

#### Why a sorted set and not `ORDER BY score`?

`SELECT … ORDER BY score DESC LIMIT 10` with an index is fine for the top 10. The hard query is **"what's my rank?"** — the database must count every row with a higher score, which is O(n) per request for 100 million players. A Redis sorted set is a skip list plus a hash table, which keeps elements ordered with per-node span counts, so `ZREVRANK` is O(log n). For very large boards where even that is too much, games often show an **approximate** rank ("top 3%") from a score histogram, and exact ranks only near the top.


## Problem: Proximity service (Yelp, "restaurants near me")

**How often asked:** common · **Builds on:** [Why](databases.md#why), [Where caches live](caching-and-search.md#where-caches-live), [Search](caching-and-search.md#search)

**Requirements**
- Given a location and radius (and optional filters like category, open now, rating), return nearby businesses ranked by distance and relevance; show business details and reviews.
- Business owners add and edit businesses; changes may take minutes to appear in search.
- Non-functional: p99 < 200 ms for search, highly available, read-heavy (businesses change rarely).
- Variant often asked next: **nearby friends**, where the points move constantly.

**Estimates**
- 100M DAU × 5 searches/day = 500M/day ≈ 6K QPS average, ~20K peak.
- 200M businesses × ~1 KB of searchable data ≈ 200 GB in a database; the **geo index alone** (ID + lat/lng + cell) is ~200M × ~30 B ≈ 6 GB — small enough to keep **in memory** on each search server.
- Writes: a few thousand business edits per minute at most.

**API**
```
GET  /v1/search/nearby?lat=&lng=&radius_m=1000&category=cafe&cursor=   → businesses + next cursor
GET  /v1/businesses/{id}
POST /v1/businesses            (owner)        PUT /v1/businesses/{id}
```

**Data model**
```
businesses (SQL, sharded by business_id): id | name | category | lat | lng | geohash
    | rating | hours | …
geo index (in memory on search nodes):     cell (geohash prefix) → [business_id, lat, lng]
reviews (separate service/store)
```

**Architecture**
```text
Client ─► LB ─► Search service (stateless, many replicas)
                  ├─ in-memory geo index (rebuilt from DB, updated via events)
                  └─ business details: cache ─► business DB (read replicas)
Owners ─► Business service ─► business DB ─► CDC/event ─► search nodes update their index
```

**How a search works**
1. Pick a geohash precision whose cells are about the size of the radius (precision 6 ≈ 1.2 km × 0.6 km).
2. Compute the user's cell **and its 8 neighbours** (the user might be at a cell's edge).
3. Collect candidates from those 9 cells, compute exact distances, drop those outside the radius, apply filters.
4. Rank (distance, rating, relevance), paginate with a cursor, fetch details from cache.
5. Too few results? Move to a coarser precision (bigger cells) and repeat.

**Deep dive: why an in-memory index and not a database query?**
`WHERE geohash LIKE 'tdr1y%'` on an indexed column works and is a fine starting point. At 20K QPS with filters and ranking, a purpose-built in-memory index on stateless search nodes is cheaper and faster, and because businesses change slowly, rebuilding it from the database or applying change events every few minutes is easy. Each node holds the whole index (6 GB), so there's no sharding of the index at all — just more replicas for more QPS.

**Deep dive: dense vs sparse areas**
A fixed geohash precision gives thousands of candidates in Manhattan and almost none in the countryside. A **quadtree** fixes this: split a cell into four whenever it has more than, say, 100 businesses, so cells are small where things are dense. Build it in memory at startup; a search walks down to the leaf containing the user and expands to neighbouring leaves.

**Nearby friends (the moving-points variant)**
- Locations change every few seconds and are only interesting while the app is open → don't write them to a database each time.
- Store the latest location in Redis (`GEOADD` with a TTL refresh), and publish each update on a **channel per user**. When a user opens the app, subscribe to their friends' channels (over a WebSocket) and filter by distance on the server.
- Scale: the hard part is the pub/sub fan-out (each update goes to all online friends), so the pub/sub layer is sharded by user ID.

**Failures**
- A search node dies → the load balancer drops it; others have the full index.
- Index lag after a business edit → acceptable (minutes); the details page always reads the database/cache.
- Region outage → search is read-only and replicated, so serve from another region.

#### Geohash, quadtree, S2 or H3?

- **Geohash** turns locations into strings, so any database with a string index can do "nearby" with prefix queries — the most portable option. Redis's `GEOADD`/`GEOSEARCH` actually store geohash-based scores in a sorted set. Weakness: cells are rectangles of different shapes at different latitudes, and edge effects force neighbour lookups.
- **Quadtree** adapts to density (small cells downtown, huge cells in the countryside) but is an in-memory structure you maintain yourself.
- **Google S2** maps the sphere onto a cube and uses a space-filling curve; cells are hierarchical and fairly uniform in area.
- **Uber H3** (open-sourced in 2018) uses hexagons. A hexagon's six neighbours are all the same distance from its centre, which makes "expand the search ring" and smoothing (e.g., surge pricing across neighbouring areas) much cleaner than with squares, whose diagonal neighbours are farther away.

For a read-heavy "restaurants near me", geohash or a quadtree is plenty, and geohash is the easiest to explain in an interview. For moving objects and area analytics (ride hailing, delivery), H3 or S2 is what the large players use.


## Problem: Ride hailing (Uber / Lyft)

**How often asked:** very common · **Builds on:** [Real-time communication](api-design.md#real-time-communication), [Strategies](databases.md#strategies), [Distributed locks](distributed-systems.md#distributed-locks)

**Requirements**
- Riders request a ride (pickup/drop); see nearby drivers and ETA; get matched to a driver; live tracking; trip lifecycle; fare and payment; ratings.
- Non-functional: match within seconds; location freshness ~5 s; a driver is never assigned two rides; highly available per city.

**Estimates**
- 1M active drivers × 1 location update / 4 s = **250K writes/s** → in-memory geo index, not a disk DB per update.
- 20M rides/day ≈ 230 ride requests/s (peaks much higher in rush hour).
- Riders polling nearby drivers: ~100K/s → served from the in-memory index.

**API**
```
Driver: POST /v1/drivers/location { lat, lng, heading, ts }   (or over a WebSocket)
        POST /v1/drivers/status   { AVAILABLE | OFFLINE }
        POST /v1/offers/{id}/accept | /decline
Rider:  GET  /v1/drivers/nearby?lat=&lng=
        POST /v1/rides            { pickup, dropoff, product } → { ride_id, fare_estimate }
        GET  /v1/rides/{id}        (+ WebSocket for live updates)
        POST /v1/rides/{id}/cancel
```

**Data model**
```
Geo index (in-memory / Redis, sharded by city/region):
    cell_id → set of available driver_ids
    driver_id → (lat, lng, ts)
drivers (SQL):  driver_id | vehicle | rating | status
rides (SQL):    ride_id | rider_id | driver_id | status | pickup | dropoff | fare
                | created_at | version
ride_events:    ride_id | from_status | to_status | ts      (audit)
location history: Kafka → cold storage (analytics, ETA training, disputes)
```

**Architecture**
```
Driver app ─(every 4 s)─► Location service ─► Geo index (cells, e.g., H3 res 8–9)
                                       └─► Kafka "locations" (history, ETA, surge)
Rider app ─► Ride service ─► Matching service
                                ├─ query cells around pickup (expand rings if too few drivers)
                                ├─ rank candidates by ETA (routing service), rating, acceptance
                                ├─ reserve driver atomically (OFFERED, TTL 15 s)
                                └─ send offer (push/WebSocket) → accept → ASSIGNED / timeout → next candidate
Trip service (state machine) ─► rides DB ; Notification over WebSocket to rider & driver
Pricing service (fare estimate + surge per cell) ; Payment service on completion
```

**Deep dive 1: geo index**
- Map lat/lng → cell (geohash, S2, or H3). Each cell holds available drivers.
- Nearby query = pickup cell + neighboring rings; expand radius until K candidates.
- Kept in memory (Redis GEO or a custom service) because of the update rate; stale entries expire if a driver stops reporting.
- Shard by city/region — matching is local.

**Deep dive 2: no double assignment**
- Atomically flip driver state `AVAILABLE → OFFERED`:
  - Redis: `SET driver:{id}:offer {ride_id} NX EX 15`, or
  - SQL: `UPDATE drivers SET status='OFFERED', ride_id=:r WHERE id=:d AND status='AVAILABLE'` (1 row = success).
- Offer expires → driver returns to AVAILABLE automatically.
- Ride state transitions use optimistic locking (`version`).

**Deep dive 3: trip state machine**
`REQUESTED → MATCHING → DRIVER_ASSIGNED → DRIVER_ARRIVED → IN_PROGRESS → COMPLETED`, plus `CANCELLED` from early states. Server validates every transition; each change is an event (audit, notifications, billing).

**Deep dive 4: ETA and surge**
- ETA from a routing engine on the road graph with live traffic (precomputed contraction hierarchies for speed), not straight-line distance.
- Surge per cell = f(open requests / available drivers) over a sliding window, smoothed to avoid oscillation.

**Failures**
- Location service node dies → drivers reconnect; index rebuilds within one update interval (4 s).
- Region outage → city served from a standby region; in-flight trips continue from the rides DB.

**Follow-ups**
- *Pooling (shared rides)?* Matching considers detour cost for existing riders; harder optimization (batch matching every few seconds).
- *Batch matching?* Instead of greedy first-come, match all requests in a 2-second window to minimize total ETA (bipartite matching).

#### How Uber's dispatch evolved

Uber has talked publicly about rewriting its dispatch system around 2014–2015: the earlier design had grown city by city and struggled with scale and new products (shared rides, delivery). The rewrite introduced a sharded, location-aware dispatch service, and Uber open-sourced **Ringpop**, a library for consistent hashing plus gossip-based membership, so dispatch nodes could own geographic shards and route requests to the right owner. Later Uber open-sourced **H3** for its geospatial indexing. The pieces map directly onto this chapter: shard by geography, keep driver locations in memory, and route each request to the node that owns that area.

#### Greedy versus batched matching

Assigning each rider the nearest available driver the instant they request is simple, but globally it can be poor: a driver who's 1 minute from rider A and 2 minutes from rider B gets sent to A, leaving B with a driver 12 minutes away. **Batched matching** collects requests for a second or two and solves an assignment problem that minimizes total wait. The cost is a short added delay before matching, and a harder optimization problem to solve every few seconds.


## Problem: Food delivery (Swiggy / DoorDash)

**How often asked:** common · **Builds on:** [Problem: Ride hailing (Uber / Lyft)](#problem-ride-hailing-uber--lyft), [Distributed transactions](distributed-systems.md#distributed-transactions), [Elasticsearch architecture](caching-and-search.md#elasticsearch-architecture)

**Requirements:** discover restaurants (by location, cuisine, ratings), menus, cart, place order, pay, restaurant accepts, assign delivery partner, live tracking, ETA, ratings.

**Services and data**
- **Restaurant/menu catalog:** SQL source of truth + Elasticsearch for discovery (geo filter + text + ranking) + cache for menus.
- **Cart:** Redis per user (AP is fine).
- **Order service:** SQL, order state machine:
  `PLACED → PAYMENT_CONFIRMED → ACCEPTED → PREPARING → READY_FOR_PICKUP → PICKED_UP → DELIVERED`, plus `CANCELLED/REFUNDED`.
- **Payment:** idempotent, saga with compensation (refund if the restaurant rejects).
- **Dispatch:** geo index of available delivery partners (like ride hailing).
- **Tracking:** partner location updates → WebSocket to the customer.

**Dispatch deep dive**
- Don't assign at order time: assign so the partner arrives when the food is ready (prep time estimate − travel time).
- Batching: combine two orders from the same/nearby restaurant going in the same direction.
- Assignment: atomic reservation of the partner (like Uber); offer → accept/timeout → next.

**Peak handling:** lunch/dinner spikes → autoscale; queue order placement; degrade non-critical features (recommendations).

**Availability changes:** restaurant toggles items/closes → event → invalidate menu cache + update search index; validate availability again at checkout.

#### What's different from ride hailing

It looks like the same dispatch problem, but there's a third party with its own timeline: the restaurant. A rider who arrives 15 minutes before the food is ready wastes 15 minutes of capacity; one who arrives late makes the food cold. So dispatch optimizes for **arrival ≈ food-ready time**, which makes prep-time prediction (by restaurant, dish, time of day, current load) a core model rather than a detail. Batching two orders from the same area into one trip is also far more valuable here than in ride hailing, because food can wait a few minutes and passengers usually can't share a trip.


## Problem: Maps and ETA (Google Maps)

**How often asked:** occasional · **Builds on:** [Geohash — turn a location into a string where nearby places share a prefix](caching-and-search.md#geohash--turn-a-location-into-a-string-where-nearby-places-share-a-prefix), [Stream processing](distributed-systems.md#stream-processing), [CDN and edge](networking.md#cdn-and-edge)

"Design Google Maps" has three separate systems hiding in it — **showing the map**, **finding a route**, and **predicting how long it takes** — and a good answer names all three, then goes deep on one.

**Requirements**
- Show a zoomable map; search for places; route from A to B (driving, walking); ETA that reflects live traffic; reroute when traffic changes.
- Non-functional: map tiles load instantly; a route in under ~1 s; ETAs accurate within a few minutes; hundreds of millions of daily users.

**Estimates**
- Route requests: 100M/day ≈ 1.2K/s average, ~5K/s at peak.
- Location pings from navigating phones: 10M active × 1 ping / 5 s = **2M pings/s** → the traffic pipeline is the write-heavy part.
- Road graph for a large country: tens of millions of intersections and road segments — a few GB in memory.

**Part 1: map tiles**
The world is cut into square tiles per zoom level (zoom z has 4^z tiles, addressed as `z/x/y`). Tiles are pre-rendered — today usually **vector tiles** (geometry, styled on the device) rather than images — stored in object storage and served through a CDN. Almost all map traffic is cacheable static content, which makes this the easy part.

**Part 2: routing**
The road network is a weighted graph: intersections are nodes, road segments are edges, weights are travel times. Plain Dijkstra on a country-sized graph explores millions of nodes per query — too slow. Production routers **precompute**:
- **Contraction hierarchies:** add "shortcut" edges that skip unimportant nodes, so a query mostly travels on highways and touches only thousands of nodes (used by open-source engines like OSRM).
- **Partition-based methods** split the graph into cells with precomputed costs across each cell, which makes it cheap to update when traffic changes edge weights.

```python
import heapq

def shortest_time(graph: dict, src: str, dst: str) -> tuple[float, list[str]]:
    """Dijkstra over travel times in minutes."""
    dist, prev, heap = {src: 0.0}, {}, [(0.0, src)]
    while heap:
        d, node = heapq.heappop(heap)
        if node == dst:
            break
        if d > dist[node]:
            continue
        for nxt, minutes in graph[node].items():
            if d + minutes < dist.get(nxt, float("inf")):
                dist[nxt], prev[nxt] = d + minutes, node
                heapq.heappush(heap, (d + minutes, nxt))
    path = [dst]
    while path[-1] != src:
        path.append(prev[path[-1]])
    return dist[dst], path[::-1]

roads = {"home": {"highway": 4, "main_st": 3}, "highway": {"office": 10},
         "main_st": {"office": 14}, "office": {}}
assert shortest_time(roads, "home", "office") == (14, ["home", "highway", "office"])
# live traffic: a jam on the highway
roads["highway"]["office"] = 25
assert shortest_time(roads, "home", "office") == (17, ["home", "main_st", "office"])
```

**Part 3: traffic and ETA**
```text
Phones ─► ingestion ─► Kafka (partitioned by region)
   ─► map matching: snap noisy GPS points to the road segment actually driven
   ─► stream job: average speed per segment per minute
   ─► live speeds store ─► router updates edge weights every minute or so
Historical speeds per segment per time-of-week (Tuesday 9:00 is slow)
   + live speeds ─► ETA model ─► ETA shown to the user
```
- Live speed alone predicts the next five minutes; for a 40-minute drive you need to predict what traffic will be *when you get there* → blend historical patterns with live data. Google described using graph neural networks for this in Google Maps (DeepMind, 2020), reporting large accuracy gains in some cities.
- **Privacy:** pings are anonymised and aggregated per segment; individual trips aren't kept in the speed pipeline.

**Failures**
- Traffic pipeline lags → fall back to historical speeds; ETAs get less precise, routing still works.
- A router node dies → stateless replicas, each holding the graph for its region.
- A road closes → an incident feed sets that edge to "impassable"; affected navigating users are rerouted.

**Why not compute routes on the phone?** Some apps do for offline maps, but live traffic, the full graph and frequent updates make server-side routing the default; the phone caches tiles and the current route.


## Problem: Rate limiter (distributed)

**How often asked:** very common · **Builds on:** [Rate limiting](reliability-security-ops.md#rate-limiting), [Redis in depth](caching-and-search.md#redis-in-depth)

**Requirements**
- Limit requests per key (user ID, API key, IP) per rule, e.g., 100/min per user, 10/s per IP on login.
- Rules configurable per endpoint and plan; multiple rules per request.
- Return 429 with headers. Add < 2 ms latency. Works across hundreds of API servers.
- Decide failure mode: **fail open** (allow on limiter failure — protects availability) for normal APIs; **fail closed** for security-critical ones (login, OTP).

**Where it runs:** API gateway / shared middleware. Also local limits inside critical services to protect themselves.

**Algorithm choice:** token bucket (allows short bursts, smooth average; 2 numbers per key) or sliding window counter (no burst at window edges). See [Rate limiting](reliability-security-ops.md#rate-limiting).

**Data model (Redis)**
```
token bucket:   rl:{rule}:{key} → hash { tokens, ts }   (ts = last refill time, ms)
                TTL ≈ 2 × time to refill the bucket
sliding window: rl:{rule}:{key}:{window_start} → counter               TTL = 2 windows
rules:          rule_id → { match: endpoint/plan, limit, window, algorithm }   (config DB, cached in gateway)
```

**Architecture**
```
Client ─► API Gateway
             ├─ rules cache (refreshed every 30 s from config service)
             ├─ rate-limit check ──► Redis Cluster (sharded by key)
             │      allowed → forward to service
             │      denied  → 429 + Retry-After
             └─ metrics: allowed/denied per rule
```

**Deep dive 1: atomicity across servers**
- Problem: two gateways read `tokens = 1` simultaneously and both allow.
- Fix: run read-modify-write **inside Redis atomically** with a Lua script (Redis runs scripts without interleaving):

```lua
-- KEYS[1] = bucket key; ARGV = capacity, refill_per_sec, now_ms
local data = redis.call('HMGET', KEYS[1], 'tokens', 'ts')
local capacity, rate, now = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
local tokens = tonumber(data[1]) or capacity
local ts = tonumber(data[2]) or now
tokens = math.min(capacity, tokens + (now - ts) / 1000 * rate)
local allowed = 0
if tokens >= 1 then
  tokens = tokens - 1
  allowed = 1
end
redis.call('HSET', KEYS[1], 'tokens', tokens, 'ts', now)
redis.call('PEXPIRE', KEYS[1], math.ceil(capacity / rate * 1000) * 2)
return {allowed, tokens}
```

- Sliding window counter alternative: `INCR` current window key + `GET` previous window key; `allowed = curr + prev × (1 − elapsed/window) < limit`.
- Sliding window log alternative: sorted set per key; `ZREMRANGEBYSCORE` older than window, `ZCARD`, `ZADD now` — exact but memory per request.

**Deep dive 2: performance at very high QPS**
- One Redis round trip per request (~0.5 ms) is fine for most systems.
- For extreme rates: each gateway keeps a **local bucket** with a slice of the global limit and syncs with Redis every 100 ms (approximate, far fewer Redis calls).
- Hot key (one API key sending 50K req/s) → local limiting handles it before Redis.

**Deep dive 3: clocks**
- Gateways' clocks differ → use Redis server time (`redis.call('TIME')`) inside the script, or accept small skew.

**Failures**
- Redis shard down → fail open with local in-memory limits as a fallback; alert.
- Config service down → keep using cached rules.

**Follow-ups**
- *Different limits per plan?* Rule lookup by `(endpoint, plan)`; plan comes from the auth token.
- *Global limit across regions?* Per-region limits (sum = global) or async sync between regions; exact global limits cost cross-region latency.
- *Queue instead of reject?* Leaky bucket / queue for background APIs; reject for interactive APIs.
- *DDoS?* Rate limiting per user doesn't stop a botnet → CDN/WAF, IP reputation, CAPTCHAs at the edge.

#### Rate limiting is one of several limiters

Stripe's 2017 post "Scaling your API with rate limiters" is a good reference because it shows rate limiting isn't one thing. They described four kinds of limiter:
1. A **request rate limiter** per user (token bucket) — the classic one in this chapter.
2. A **concurrent requests limiter** — caps how many requests a user can have *in flight*, which protects against expensive slow endpoints better than a per-second rate.
3. A **fleet usage load shedder** — reserves a share of total capacity for critical requests (like charges) and sheds non-critical traffic when the fleet is busy.
4. A **worker utilization load shedder** — when workers are saturated, sheds lower-priority traffic first.

Mentioning the last three turns a standard answer into a strong one: per-user fairness is only half the job; protecting the system as a whole under overload is the other half ([Bulkheads, load shedding, graceful degradation](reliability-security-ops.md#bulkheads-load-shedding-graceful-degradation)).
