# Design interview fundamentals

How the system design round is graded, the 45-minute framework, estimation, and how to present your own work.

## Contents

- [What the SDE2 bar looks like](#what-the-sde2-bar-looks-like)
- [The 45-minute framework](#the-45-minute-framework)
- [Back-of-the-envelope estimation](#back-of-the-envelope-estimation)
  - [Numbers to memorize](#numbers-to-memorize)
  - [Method](#method)
  - [Worked example 1: social feed](#worked-example-1-social-feed)
  - [Worked example 2: chat](#worked-example-2-chat)
  - [Worked example 3: URL shortener](#worked-example-3-url-shortener)
- [Presenting a system you built](#presenting-a-system-you-built)
  - [How to structure the answer](#how-to-structure-the-answer)
  - [Questions to prepare for every project](#questions-to-prepare-for-every-project)
  - [Example: walking through an asynchronous processing pipeline](#example-walking-through-an-asynchronous-processing-pipeline)
- [Common mistakes and phrases that help](#common-mistakes-and-phrases-that-help)

---

## What the SDE2 bar looks like

| Signal | SDE1 | **SDE2 (target)** | Senior |
|---|---|---|---|
| Requirements | Needs prompting | **Drives it, picks a scope, states non-functional needs** | Finds hidden requirements |
| Estimation | Skips | **Rough numbers that change design choices** | Uses numbers to compare options |
| Design | Boxes connected | **Working end-to-end design; every box has a reason** | Several options compared deeply |
| Data model | Vague | **Tables/keys/partition keys + DB choice with reasons** | Access-pattern driven, migrations |
| Deep dive | Shallow | **Goes deep on 1–2 components (cache, queue, sharding, consistency)** | Goes deep anywhere |
| Tradeoffs | Rare | **States the tradeoff of each major choice** | Quantifies them |
| Failure | Ignored | **Retries, idempotency, replication, single points of failure** | Multi-region, ops, cost |

**Why SDE2 candidates fail:** no numbers, no data model, picking technologies by name ("use Kafka") without saying why, never discussing failure, and monologuing without checking what the interviewer wants to dig into.


## The 45-minute framework

| Step | Time | Output |
|---|---|---|
| 1. Functional requirements | 3–5 min | 3–5 core features. Say what's **out of scope**. |
| 2. Non-functional requirements | 2–3 min | Scale (DAU, data size), latency target (p99), availability vs consistency, durability, read/write ratio. |
| 3. Estimates | 3–5 min | QPS (avg + peak), storage/year, bandwidth. Only numbers that affect the design. |
| 4. API | 3–5 min | 3–6 endpoints: method, path, params, response. |
| 5. Data model | 5 min | Entities, keys, partition key, indexes. DB choice + why. |
| 6. High-level design | 10 min | Diagram. Walk one write path and one read path end to end. |
| 7. Deep dives | 10–15 min | The hard part of *this* problem. Ask the interviewer which part to go deep on. |
| 8. Wrap up | 2–3 min | Bottlenecks, failure modes, monitoring, next steps. |

**Requirements checklist (ask these out loud):**
- Who are the users and how many (DAU, peak concurrent)?
- Read-heavy or write-heavy? Ratio?
- Latency target? Real-time or eventual?
- Can data be stale? For how long? Can we lose data?
- Global or one region? Mobile, web, or both?
- Any hard rule (no double booking, no double charge)?

**Walk-through example (first 2 minutes of "design Instagram"):**
> "Core features: upload photo, follow users, home feed, like/comment. Out of scope: stories, DMs, ads, search. Non-functional: 500M DAU, feed p99 under 300 ms, very read-heavy, feed can be a few seconds stale, uploads must never be lost. I'll estimate next."


## Back-of-the-envelope estimation

### Numbers to memorize

**Time conversions**
- 1 day = 86,400 s ≈ **10^5 s** (use 100K for quick math)
- 1 month ≈ 2.5 × 10^6 s · 1 year ≈ 3 × 10^7 s
- **1M/day ≈ 12/s** · 10M/day ≈ 120/s · 100M/day ≈ 1.2K/s · 1B/day ≈ 12K/s
- Peak ≈ 2–3× average (5–10× for events like sales, New Year)

**Powers of two**
- 2^10 ≈ 1 thousand (KB) · 2^20 ≈ 1 million (MB) · 2^30 ≈ 1 billion (GB) · 2^40 ≈ 1 trillion (TB) · 2^50 = PB

**Sizes**
- char (ASCII) 1 B · int32 4 B · int64/timestamp 8 B · UUID 16 B
- Short text row (tweet + metadata) ≈ 0.5–1 KB · user profile ≈ 1 KB
- Compressed photo ≈ 200 KB–2 MB · 1 min 1080p video ≈ 50–100 MB · 1 min audio ≈ 1 MB

**Latency (order of magnitude)**

| Operation | Time |
|---|---|
| L1 cache reference | ~1 ns |
| Main memory reference | ~100 ns |
| Compress 1 KB (fast codec) | ~2 µs |
| Read 1 MB sequentially from memory | ~10 µs |
| SSD random read | ~100 µs |
| Read 1 MB sequentially from SSD | ~1 ms |
| Round trip within a data center | ~0.5 ms |
| HDD seek | ~10 ms |
| Round trip US ↔ Europe | ~80–150 ms |

Takeaways: memory ≫ SSD ≫ network ≫ disk seek. Avoid cross-region calls in the request path. Batch small network calls.

**Single-machine capacity (ballpark — for deciding whether to scale out)**

| Component | Rough capacity |
|---|---|
| Stateless app server | 1K–10K req/s (depends on work per request) |
| Postgres/MySQL (good hardware) | ~10K–50K simple reads/s, ~5K–10K+ simple writes/s (conservative planning numbers; measure yours); a few TB comfortably |
| Redis | ~100K ops/s per node (single-threaded command execution) |
| Cassandra node | ~10K+ writes/s per node, scales linearly |
| Kafka broker | hundreds of MB/s |
| Elasticsearch node | hundreds to a few thousand queries/s (query-dependent) |
| WebSocket server | 50K–100K+ concurrent connections |
| Network card | 10 Gbps ≈ 1.25 GB/s |

### Method

1. **Traffic:** DAU × actions per user per day ÷ 10^5 = average QPS. × 2–3 = peak.
2. **Read/write split:** separate the two; they scale differently.
3. **Storage:** writes per day × size × retention. Add replication factor (×3) if asked.
4. **Bandwidth:** QPS × response size.
5. **Memory for cache:** 80/20 rule — cache 20% of daily read data.
6. **Servers:** peak QPS ÷ per-server capacity (with headroom).

### Worked example 1: social feed

- 200M DAU, each opens feed 10×/day → 2B reads/day ≈ **23K QPS**, peak ~70K.
- Each user posts 0.5×/day → 100M posts/day ≈ **1.2K writes/s**.
- Post = 1 KB text/metadata → 100 GB/day → **~36 TB/year** (before replication) → needs sharding.
- Images: 20% of posts have a 500 KB image → 20M × 0.5 MB = 10 TB/day → object storage + CDN.
- Feed cache: 200M users × 800 post IDs × 8 B ≈ 1.3 TB → Redis cluster (≈ 20–30 nodes with headroom).

### Worked example 2: chat

- 100M DAU × 50 messages/day = 5B/day ≈ **58K msg/s**, peak ~150K.
- 5B × 200 B = 1 TB/day → wide-column store.
- 20M concurrent connections ÷ 50K per gateway = **400 gateway servers** (+ headroom).

### Worked example 3: URL shortener

- 100M new URLs/day ≈ 1.2K writes/s average; at 100:1 reads → ≈ 120K reads/s average, ~300K/s at peak.
- 5 years ≈ 180B URLs × 500 B ≈ **90 TB**.
- 62^7 ≈ 3.5 × 10^12 > 180 × 10^9 → **7-char base62 codes**.

**Tip:** round aggressively, say the numbers out loud, and state the *consequence* ("70K reads/s → one DB can't do it → cache + replicas").


## Presenting a system you built

Interviewers often say: *"Design the system you built, at 10× scale."* Prepare 2–3 of your own projects this way, with real numbers.

### How to structure the answer

1. **Context (1 min):** what the product does, who uses it, scale (QPS, data size, users).
2. **Architecture (5 min):** draw it — clients, APIs, stores, queues, caches, external dependencies.
3. **Your part:** say clearly what you owned vs what the team or platform owned.
4. **Key decisions and tradeoffs:** for each major choice, the alternative you rejected and why.
5. **Hard problems:** one or two incidents or bottlenecks — how you measured, fixed, and verified.
6. **10× scale:** what breaks first and what you'd change.

### Questions to prepare for every project

- **Scale:** requests per second, data size, number of users, growth rate — and how you measured them.
- **Why this design:** for each major choice (database, queue, cache, sync vs async), the alternative you rejected and why.
- **Consistency:** what can be stale, for how long, and what must be exact.
- **Failures:** what happens when each dependency is slow or down; retries, idempotency, timeouts, fallbacks.
- **Bottleneck story:** one performance or reliability problem — how you found it (metrics, traces, profiling), fixed it, and verified the fix.
- **Operations:** deploys, monitoring and alerts, on-call incidents, rollbacks.
- **10× growth:** what breaks first, what you'd change, what you'd keep.
- **Ownership:** what you built yourself vs what the team or platform provided.

### Example: walking through an asynchronous processing pipeline

- **Context:** documents arrive from several sources and must be parsed, enriched and indexed for search.
- **Sketch:** source → API stores a job → queue fans out per-document tasks → workers (parse → enrich → index) → fan-in marks the job complete.
- **Decisions:** queue for spike absorption and retries; idempotent workers keyed by document ID + version; dead-letter queue for permanently bad inputs; per-tenant queues so one tenant can't starve others.
- **Failure story:** a malformed document crashed workers repeatedly (poison message) → added per-message error handling + DLQ + alert → pipeline kept flowing while the bad input waited for a fix.
- **10×:** autoscale workers on queue depth, batch index writes, partition the queue by tenant.
- Concepts behind each part: [idempotency](api-design.md#idempotency), [messaging and failure handling](distributed-systems.md#failure-handling-patterns), [backpressure](distributed-systems.md#backpressure).


## Common mistakes and phrases that help

**Mistakes**
- Drawing boxes before requirements and numbers.
- Choosing a database by brand name without an access-pattern reason.
- No data model, no partition key.
- Missing the hard part of the problem (celebrity fan-out, hot seats, hot keys, ordering).
- Strong consistency everywhere (slow, expensive) or eventual everywhere (double bookings).
- No idempotency on retried writes.
- Not discussing failure of each component.
- Over-engineering (multi-region active-active when nobody asked).
- Talking non-stop without checking in.

**Phrases**
- "Reads outnumber writes 100:1, so I'll optimize the read path and accept a few seconds of staleness."
- "This needs strong consistency because a double booking costs money, so this check happens in a DB transaction, not in the cache."
- "This box is a single point of failure; I'll run two across zones and fail over with a health check."
- "I'm choosing X over Y because …; the cost is …; if requirement Z changes, I'd switch to Y."
- "Which part would you like me to go deeper on — the fan-out or the storage?"
