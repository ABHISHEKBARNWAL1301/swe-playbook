# SWE Playbook

Study notes and curriculum material covering Python, data structures & algorithms, and system design — used as a revision reference and as teaching material.

Every file stands on its own: no chapter numbers, its own table of contents, and links between files where topics connect.

## Structure

### [Design/](Design/) — System design (HLD + LLD)

- [fundamentals.md](Design/fundamentals.md) — what the bar looks like, the 45-minute framework, estimation, presenting a system you built, common mistakes
- [networking.md](Design/networking.md) — OSI/TCP-IP, TLS, DNS, HTTP, load balancing, proxies, gateways, service discovery, CDN
- [api-design.md](Design/api-design.md) — REST, gRPC, GraphQL, pagination, idempotency, versioning, real-time APIs
- [caching-and-search.md](Design/caching-and-search.md) — caching, search and inverted indexes, special data structures
- [databases.md](Design/databases.md) — SQL, relational internals, NoSQL modeling, replication, sharding, storage types
- [distributed-systems.md](Design/distributed-systems.md) — consistency, consensus, distributed transactions and locks, messaging and streams
- [reliability-security-ops.md](Design/reliability-security-ops.md) — resilience, security, observability, architecture and deployment
- [hld-problems.md](Design/hld-problems.md) — classic HLD problems with full solutions (URL shortener, chat, feed, Uber, Kafka, …)
- [ai-engg.md](Design/ai-engg.md) — LLMs, prompting, tool calling, agents, MCP, RAG, evals, serving, cost, safety
- [ai-system-design.md](Design/ai-system-design.md) — GenAI system design approach and problems (chatbot, RAG Q&A, support agent, coding agent, LLM gateway, recsys)
- [lld-oop.md](Design/lld-oop.md) — LLD round, OOP, UML, SOLID, modeling, design patterns, machine-coding layout
- [lld-problems.md](Design/lld-problems.md) — machine-coding problems with runnable solutions (parking lot, Splitwise, elevator, LRU/LFU, …)
- [concurrency.md](Design/concurrency.md) — threads, locks, asyncio, the LeetCode concurrency set, thread-safe designs
- [os.md](Design/os.md) — processes, scheduling, memory, file systems, I/O, IPC
- [devops.md](Design/devops.md) — cloud, DNS, SSH, reverse proxies, TLS, Docker, deployment

### [DSA/](DSA/) — Data structures & algorithms

- [linear.md](DSA/linear.md) — arrays, strings, hashing, sorting, stacks, queues
- [linkedlist-trees-tries.md](DSA/linkedlist-trees-tries.md) — linked lists, trees and BSTs, tries, heaps
- [binary-search-recursion-backtracking.md](DSA/binary-search-recursion-backtracking.md) — binary search, recursion, backtracking
- [graphs.md](DSA/graphs.md) — BFS/DFS, topological sort, union-find, shortest paths, MST, SCC
- [dp.md](DSA/dp.md) — greedy and dynamic programming
- [advanced.md](DSA/advanced.md) — Bloom filters/GeoHash/Merkle trees, bit tricks, math, KMP/Z/Manacher, Fenwick/segment trees, advanced graphs and DP, ordered sets, randomized algorithms
- [python.md](DSA/python.md) — start here: how to approach a problem, complexity analysis, pattern cheat sheet, and the Python reference (containers, complexity, language internals)
- [dsa-tracker.xlsx](DSA/dsa-tracker.xlsx) — progress tracker for 476 problems: the 140 Blind 75 + LeetCode 75 problems from the notes plus 336 more for extra practice: mark Todo/Done (row turns green), ⭐ Revisit (most-asked start starred), add notes; Companies column + one sheet per big company (Google, Meta, Amazon, …) that mirrors your Status; the Summary sheet shows % done per topic and per company

DSA problem lists only cover Blind 75 + LeetCode 75. Each pattern has a template, at least one worked question (✅), and a checklist of the rest to solve (⬜).

## Usage

Browse topic files directly, or use them as a revision sheet before interviews. Most problems map to one or two of the patterns documented in each file; recognizing the pattern is half the solution.
