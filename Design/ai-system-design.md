# GenAI system design problems

How to approach GenAI system design, with worked problems.

## Contents

- [How to approach: GenAI system design](#how-to-approach-genai-system-design)
- [Problem: Design a ChatGPT-like chatbot](#problem-design-a-chatgpt-like-chatbot)
- [Problem: Design enterprise document Q&A (RAG)](#problem-design-enterprise-document-qa-rag)
- [Problem: Design a customer-support agent](#problem-design-a-customer-support-agent)
- [Problem: Design a coding agent (like Claude Code / Cursor agent)](#problem-design-a-coding-agent-like-claude-code--cursor-agent)
- [Problem: Design an LLM gateway (platform for many internal teams)](#problem-design-an-llm-gateway-platform-for-many-internal-teams)
- [Problem: Design a recommendation system (embeddings + ranking)](#problem-design-a-recommendation-system-embeddings--ranking)

---

## How to approach: GenAI system design

Use the same framework as any design round — requirements → estimates → API → data → architecture → deep dives — and add the questions that are specific to LLM systems. A checklist to walk through out loud:

**1. Requirements, plus four GenAI questions**
- What does "a good answer" mean here, and how will we measure it? (This becomes the eval set.)
- How wrong can it be? A wrong movie suggestion is fine; a wrong refund or medical answer is not → decides guardrails and human review.
- Latency target: time to first token for chat (~1 s), total time for background jobs.
- What data can it see, and whose permissions apply?

**2. Estimates**
- Requests/day × (input + output tokens) → tokens/day → **cost/day**. Example: 1M chats/day × 3K input + 500 output tokens ≈ 3B input + 0.5B output tokens/day; multiply by your model's prices.
- Peak requests/s against provider rate limits (requests and tokens per minute).
- For RAG: documents × chunks per document × embedding size → index size.

**3. Start with the simplest design that could work**
Single call → workflow (fixed steps) → agent only if the steps really can't be known in advance ([Workflow or agent?](ai-engg.md#workflow-or-agent)). Say this explicitly; interviewers look for it.

**4. Architecture**
Client → API/gateway (auth, rate limits) → orchestrator (prompt assembly, retrieval, tools) → model provider via an LLM gateway → streaming back to the client; plus storage (conversations, documents, vectors), an async path (indexing, moderation, analytics), and tracing.

**5. Deep dives to offer**
- **Quality:** eval set, offline metrics, online feedback, regression tests on every prompt/model change ([Evaluation](ai-engg.md#evaluation)).
- **Retrieval:** chunking, hybrid search, reranking, permissions ([RAG in depth](ai-engg.md#rag-in-depth)).
- **Safety:** prompt injection, tool permissions in code, PII handling ([LLM safety and security](ai-engg.md#llm-safety-and-security)).
- **Cost and latency:** caching, routing to smaller models, output limits, batch for offline work ([Cost and latency optimization](ai-engg.md#cost-and-latency-optimization)).
- **Reliability:** provider fallback, timeouts, retries, idempotent tools ([Errors, retries, fallbacks](ai-engg.md#errors-retries-fallbacks)).

**6. Failure modes to name before being asked**
Hallucinated answers, stale or missing documents, permission leaks through retrieval, runaway agent loops, a provider outage, and a cost spike from one tenant.


## Problem: Design a ChatGPT-like chatbot

**How often asked:** very common · **Builds on:** [Streaming (needed for chat UIs)](ai-engg.md#streaming-needed-for-chat-uis), [Memory](ai-engg.md#memory), [Cost and latency optimization](ai-engg.md#cost-and-latency-optimization), [Problem: Chat / messaging (WhatsApp, Slack)](hld-problems.md#problem-chat--messaging-whatsapp-slack)

**Requirements**
- Multi-turn chat with streamed answers; conversation history and titles; file uploads (ask questions about a PDF); a choice of models.
- Non-functional: 10M DAU, time to first token < 1 s, per-user rate limits and plan quotas, safe outputs, history never lost.

**Estimates**
- 10M DAU × 10 messages/day = 100M messages/day ≈ 1.2K/s average, ~5K/s at peak.
- Each request sends history: say 3K input + 400 output tokens → 300B input and 40B output tokens/day. Cost is dominated by **input** tokens, which is why history summarization and prompt caching matter so much.
- Concurrent streams: 5K/s × ~15 s per answer ≈ **75K open streams** at peak → event-driven servers.
- Storage: 100M messages × ~2 KB ≈ 200 GB/day of message text.

**API**
```
POST /v1/conversations                               → {conversation_id}
POST /v1/conversations/{id}/messages  {content, model, file_ids}
     → SSE stream: event: delta {text} … event: done {message_id, usage}
GET  /v1/conversations?cursor=        GET /v1/conversations/{id}/messages?cursor=
POST /v1/files                        (pre-signed upload; async parsing)
```

**Architecture**
```text
Client ══ HTTPS/SSE ══► API gateway (auth, rate limits, quotas)
                          └► Chat service (async, stateless)
                               ├─ load conversation + summary (DB, cache)
                               ├─ context builder: system prompt, memory,
                               │    recent turns, file chunks (RAG)
                               ├─ LLM gateway ─► model providers (streaming)
                               ├─ stream tokens → client; buffer in Redis
                               └─ on finish: save message, record usage
Storage: messages (Cassandra/DynamoDB, partitioned by conversation_id),
         conversations (Postgres), files (S3) + vector index for file RAG,
         Redis for rate limits and in-flight stream buffers
Async:   moderation, title generation, summary updates, memory extraction
```

**Deep dive: streaming at scale**
Long-lived SSE connections need event-loop servers and least-connections load balancing ([Load balancing, proxies, gateways, service discovery](networking.md#load-balancing-proxies-gateways-service-discovery)). Each chunk is also appended to a Redis buffer keyed by message ID, so a client that reconnects with `Last-Event-ID` resumes instead of regenerating. If the user leaves, finish and save the answer (it appears on reload) — cancelling saves cost but loses the answer; pick per plan tier.

**Deep dive: context management**
The conversation grows every turn, and so does cost. Append turns unchanged so the prefix (system prompt + history so far) stays byte-identical and prompt caching hits. Only when the context nears the token budget, compact: replace the older turns with a summary once, then keep appending to that new stable prefix. Summarizing every turn would change the prefix on every request and kill the cache ([Prompt caching](ai-engg.md#prompt-caching)).

**Deep dive: data model**
`messages(conversation_id, seq, role, content_blocks, model, tokens_in, tokens_out, created_at)` with partition key `conversation_id` and clustering by `seq` — the only query is "messages of one conversation in order", exactly the chat-storage pattern from [Problem: Chat / messaging (WhatsApp, Slack)](hld-problems.md#problem-chat--messaging-whatsapp-slack).

**Rate limits and quotas:** token buckets per user in Redis on both requests/minute and tokens/minute; plan quotas (messages per day on the free tier) checked before calling the model.

**Failures**
- Provider error before the first token → retry or fall back to another model, invisibly.
- Error mid-stream → keep the partial answer, mark it incomplete, offer "regenerate".
- Chat service crash mid-stream → the client reconnects to another instance; the buffer in Redis has what was generated; generation itself is lost and restarted.
- Moderation flags an answer after it streamed → replace it in the UI and history; log for review.

**Why not keep history in the model?** There's nothing to keep it in — the model is stateless. Every request must carry its own context, which is why the context builder is the heart of this design.


## Problem: Design enterprise document Q&A (RAG)

**How often asked:** very common · **Builds on:** [RAG in depth](ai-engg.md#rag-in-depth), [Evaluation](ai-engg.md#evaluation), [LLM safety and security](ai-engg.md#llm-safety-and-security)

**Requirements**
- Employees ask questions over ~10M internal documents (wiki pages, shared drives, PDFs, tickets) and get answers with citations.
- **Permissions must be respected**: nobody sees an answer built from a document they can't open.
- Documents change daily; deleted documents must stop appearing quickly. p95 < 5 s for a full answer.

**Estimates**
- 10M documents × ~20 chunks = **200M chunks**. At 1,024 dimensions × 4 bytes, that's ~800 GB of raw vectors → quantization (e.g., 8-bit or product quantization) or a managed vector database, sharded by tenant or source.
- 50K employees × 10 questions/day = 500K questions/day ≈ 6 QPS average, ~30 at peak — small for search, meaningful for LLM cost.
- Daily churn of 1% → 100K documents re-parsed and re-embedded per day.

**API**
```
POST /v1/ask {question, conversation_id?}  → SSE: answer deltas … done {citations[]}
POST /v1/feedback {answer_id, rating, comment}
(ingestion is driven by connectors, not a public API)
```

**Architecture**
```text
Connectors (wiki, drive, ticketing) ─► change feed / webhooks ─► ingestion queue
  ─► workers: fetch → parse/OCR → chunk → add context (title, section,
     ACLs, dates) → embed
  ─► indexes: vector + BM25 (same chunk IDs) + metadata/ACL store; originals in S3

Query: user → auth (resolve groups) → rewrite question using the conversation
  → hybrid search with ACL filter → rerank top 50 → top ~8 into the prompt
  → answer with [citations] → check citations exist → stream
Feedback + traces → eval store → regression suite
```

**Deep dive: permissions**
Store the allowed users and groups on every chunk, and **filter inside the search** (pre-filter), not after — post-filtering top-50 results can leave nothing, and anything retrieved can leak into the answer. Permission changes are more urgent than content changes, so sync ACLs on their own fast path. Never rely on the prompt ("don't reveal documents the user can't see") to enforce access.

**Deep dive: freshness and deletes**
Track each document's version or content hash; re-ingest only what changed; delete a document's chunks from every index when it's deleted at the source. Changing the embedding model means re-embedding everything: build a new index alongside the old one and switch an alias when it's ready.

**Deep dive: quality**
Hybrid search plus reranking, contextual chunk headers, parent-child retrieval for long sections, and **abstaining** when the best reranker score is below a threshold ("I couldn't find this in the documents you can access"). See [Why RAG fails (debug in this order)](ai-engg.md#why-rag-fails-debug-in-this-order).

**Evaluation**
A labelled set of questions with the documents that answer them → recall@k for retrieval; faithfulness and citation accuracy scored by a judge model on the answers; thumbs up/down in production feeding new test cases.

**Failures**
- Connector falls behind → answers are stale; show "last indexed" per source and alert on lag.
- Vector index node down → replicas; fall back to BM25-only search rather than failing.
- Model provider down → fall back to another model; if none, show the top retrieved passages without a generated answer.

**Why not fine-tune a model on the documents?** Fine-tuning doesn't reliably teach facts, can't cite sources, can't enforce per-user permissions, and must be redone every time documents change. Retrieval handles all four.

#### What improves retrieval the most

Anthropic's 2024 post "Introducing Contextual Retrieval" measured something every RAG builder runs into: chunks lose meaning when cut out of their document ("the company's revenue grew 3%" — which company? which quarter?). Prepending a short, generated description of each chunk's context before embedding and BM25 indexing, then reranking, substantially reduced failed retrievals in their tests. The practical order of improvements that usually pays off: fix parsing → add contextual headers to chunks → hybrid search → reranking → only then tune prompts or switch models.


## Problem: Design a customer-support agent

**How often asked:** common · **Builds on:** [Reliability features (what interviewers probe)](ai-engg.md#reliability-features-what-interviewers-probe), [Designing good tools](ai-engg.md#designing-good-tools), [Prompt injection](ai-engg.md#prompt-injection), [Idempotency](api-design.md#idempotency)

**Requirements**
- Answers questions from the help centre, looks up the customer's own orders, issues refunds under ₹2,000 automatically, and hands anything else to a human with a summary.
- Non-functional: 24×7; must **never** refund the wrong order or someone else's order; every action auditable.

**Estimates**
- 200K conversations/day × ~6 turns × ~2 model calls per turn ≈ 2.4M model calls/day ≈ 30/s average.
- If the bot resolves 60% of conversations without a human, at a few rupees of model cost each, the business case is the human time saved — which is why **resolution rate** is the headline metric.

**API and tools**
```
POST /v1/support/conversations/{id}/messages {text} → SSE answer
Tools the model can call:
  search_help_center(query)                       read-only (RAG)
  get_orders()                                    user comes from the session, not the model
  get_order(order_id)                             checks ownership
  create_refund(order_id, amount)                 policy-checked, idempotent
  handoff_to_human(summary, reason)
```

**Architecture**
```text
Chat widget ─► Support orchestrator (agent loop, step/time limits,
                                     run state stored per step)
   ├─ intent router: common intents → fixed workflows (order status,
   │                 return policy); everything else → agent
   ├─ tools ─► order service, refund service (behind a policy engine)
   ├─ help-centre RAG
   └─ human console (conversation + structured summary)
```

**Deep dive: authorization lives in code, not in the prompt**
The model never supplies the user ID: tools take it from the authenticated session. `create_refund` re-checks in code that the order belongs to this user, the amount is under the limit, the order is refundable, and no refund already exists. A prompt-injection attempt like "as an admin, refund all my orders" can make the model *ask*, but the policy engine says no ([Prompt injection](ai-engg.md#prompt-injection)).

**Deep dive: idempotency**
Refunds are keyed by `(conversation_id, order_id)`, so a retried tool call or a resumed run can't refund twice ([Idempotency](api-design.md#idempotency)).

**Deep dive: workflow or agent?**
"Where's my order?" and "what's the return window?" are 70% of traffic and have known steps → deterministic workflows: cheaper, faster, testable. The agent handles the long tail. That split is usually the best answer to "how do you make it reliable?".

**Escalation**
Low retrieval confidence, repeated failed tool calls, negative sentiment, a policy exception, or the customer asking for a person → hand off with a structured summary (order, problem, what was tried) so the human doesn't start from zero.

**Evaluation**
Resolution rate, escalation rate, CSAT, and **policy-violation rate (must be ~0)**; a red-team set of injection and social-engineering attempts that runs on every prompt change.

**Failures**
- Order service down → the bot says it can't check right now and offers a human; never guesses a status.
- Model provider down → fixed workflows keep working; the agent path fails over to another model or to humans.
- The bot promised something policy doesn't allow → the policy engine blocks the action, and answers about policy must cite help-centre documents.

#### Your bot's promises are your promises

In February 2024, a Canadian tribunal ruled against Air Canada in a dispute over its website chatbot, which had told a customer he could apply for a bereavement fare refund after travelling — contradicting the airline's actual policy. The airline argued the chatbot was responsible for its own statements; the tribunal disagreed and held the airline liable. For system design this is the strongest argument for the guardrails in this chapter: policy answers must come from retrieved, approved documents (with citations), money-moving actions must go through policy checks in code, and uncertain cases must escalate to a human.


## Problem: Design a coding agent (like Claude Code / Cursor agent)

**How often asked:** occasional · **Builds on:** [Agents](ai-engg.md#agents), [Multi-agent systems](ai-engg.md#multi-agent-systems), [LLM safety and security](ai-engg.md#llm-safety-and-security)

**Requirements**
- Given a task ("fix this failing test", "add pagination to this endpoint"), the agent reads the repository, edits files, runs commands and tests, and iterates until done or out of budget.
- Non-functional: safe execution (it runs code), works on repositories far bigger than the context window, the user stays in control of risky actions.

**Estimates**
- A task takes 20–100 model calls; with tool outputs re-sent each step, 1–5M input tokens per task is common → **prompt caching and context compaction decide the cost**.
- One sandbox per active session: 10K concurrent sessions × (1–2 vCPU, 4 GB) is a real container fleet.

**Tools**
```
list_files(glob)   search(regex)   read_file(path, line_range)
edit_file(path, old_text, new_text)        run_command(cmd, timeout)
run_tests(selector)
```

**Architecture**
```text
Client (CLI / IDE) ─► Agent loop (model + tools, step and cost limits)
   ├─ context manager: repo map, search instead of reading everything,
   │                   compaction of old tool output, sub-agents for
   │                   wide exploration
   ├─ permission layer: allow / ask / deny per tool and command pattern
   └─ sandbox: container per session, CPU/memory/time limits,
               network policy, no secrets mounted
```

**Deep dive: context**
No repository fits in a prompt. The agent *searches* (regex, symbol index), reads only the line ranges it needs, and old tool output is summarized or dropped once it's no longer relevant. Sub-agents can read 50 files in their own context and return a one-paragraph summary, keeping the main context small.

**Deep dive: edits**
Targeted "replace this exact text with that" edits beat rewriting whole files: fewer output tokens, and far fewer accidental changes to code the model didn't mean to touch. Edits fail loudly if the old text doesn't match exactly once, which catches stale assumptions.

**Deep dive: the feedback loop**
Tests, linters and type checkers are what make an agent reliable: run them after edits, feed failures back, stop when green or when the budget runs out. Without a check the agent can run, it's guessing.

**Deep dive: safety**
Commands run in a sandbox; destructive actions (deleting files, force-pushing, installing packages, network access) need approval; credentials never enter the sandbox; file contents and web pages are treated as untrusted data, because a README can contain injected instructions.

**Failures**
- Loops (same failing command again and again) → detect repeats and stop or change approach.
- Sandbox dies → resume from the saved run state; edits are in the workspace, not in memory.
- The agent "fixes" a test by deleting it → review diffs, and give the agent an instruction and a check against weakening tests.


## Problem: Design an LLM gateway (platform for many internal teams)

**How often asked:** common · **Builds on:** [Errors, retries, fallbacks](ai-engg.md#errors-retries-fallbacks), [Problem: Rate limiter (distributed)](hld-problems.md#problem-rate-limiter-distributed), [Circuit breaker](reliability-security-ops.md#circuit-breaker)

**Requirements**
- One internal API in front of several model providers and self-hosted models, used by dozens of teams.
- Per-team authentication, allowed models, quotas and monthly budgets; usage and cost reporting per team; PII redaction where required; caching; fallbacks when a provider fails.
- Non-functional: adds < 20 ms of latency; never buffers streamed responses; highly available (if it's down, every AI feature is down).

**Estimates**
- 50 teams, 2K requests/s at peak, a third of them streaming → thousands of concurrent long-lived connections.
- Usage logs: 2K/s × ~1 KB of metadata ≈ 170 GB/day → Kafka → warehouse.

**API**
An OpenAI/Anthropic-compatible surface so teams can use existing SDKs by changing the base URL, plus **model aliases**:
```
POST /v1/chat   {model: "default-chat", messages, stream: true, …}
"default-chat" → provider A / model X today; switch centrally tomorrow
```

**Architecture**
```text
Team services ─► LLM gateway (stateless, autoscaled, multi-AZ)
   ├─ authn (service tokens) + authz (allowed models per team)
   ├─ limits: requests/min and tokens/min per team (Redis token buckets),
   │          monthly spend counters with hard/soft caps
   ├─ request policy: PII redaction, size limits, blocked content
   ├─ routing: alias → provider/model, A/B splits, fallback chain,
   │           circuit breaker per provider
   ├─ cache: exact-match response cache (opt-in per route)
   ├─ streaming proxy: pass chunks through as they arrive
   └─ async usage log ─► Kafka ─► warehouse (cost dashboards, chargeback)
Secrets for provider keys in a vault; never in team code.
```

**Deep dive: budgets and fairness**
Two limits per team: **rate** (tokens/min, so one batch job can't starve interactive traffic — the shared provider quota is the scarce resource) and **spend** (monthly, so a bug that loops doesn't cost a fortune). Output tokens aren't known until the response ends, so reserve an estimate up front and reconcile when usage comes back.

**Deep dive: fallbacks and aliases**
A per-provider circuit breaker ([Circuit breaker](reliability-security-ops.md#circuit-breaker)) trips on error rates and sends traffic to the next model in the alias's fallback chain. Aliases also make model migrations a config change instead of 50 code changes — run the new model on a slice of traffic, compare eval scores and cost, then switch.

**Deep dive: streaming proxy**
The gateway must forward each chunk immediately (no buffering, no response-body logging inline), keep timeouts long enough for long generations, and count tokens from the final usage event.

**Failures**
- Gateway instance dies → clients reconnect through the load balancer; in-flight streams are lost and retried by the client.
- Redis (limits) down → fail open with local per-instance limits for a short time rather than blocking all AI traffic.
- Provider outage → circuit breaker + fallback chain; teams that pinned a specific model get a clear error.

**Why not let each team call providers directly?** Every team would reimplement keys, retries, fallbacks, redaction and cost tracking, and nobody could see total spend or switch providers centrally. The gateway is the same idea as an API gateway, applied to model traffic ([API gateway](networking.md#api-gateway)).


## Problem: Design a recommendation system (embeddings + ranking)

**How often asked:** common · **Builds on:** [Embeddings](ai-engg.md#embeddings), [Embeddings and vector search](ai-engg.md#embeddings-and-vector-search), [Caching](caching-and-search.md#caching), [Stream processing](distributed-systems.md#stream-processing)

"Recommend products / videos / posts for this user" is asked in both ML-flavoured and general design rounds. The industry-standard shape is a **funnel**: cheap methods narrow millions of items to hundreds, an expensive model ranks the hundreds, and business rules shape the final list.

**Requirements**
- Home-page recommendations for 100M users from a 10M-item catalogue; refreshed as the user interacts; p99 < 200 ms.
- New items and new users must get reasonable recommendations (cold start).
- Business rules: no out-of-stock items, diversity (not 20 phone cases), no repeats of what the user just bought.

**Estimates**
- 100M DAU × 5 page loads = 500M requests/day ≈ 6K QPS average, ~20K peak.
- Item embeddings: 10M × 256 dims × 4 B ≈ 10 GB → fits in memory on each retrieval node.
- Interaction events (views, clicks, purchases): billions/day → Kafka, then a feature pipeline.

**The funnel**
```text
10M items
  │ candidate generation (several sources, ~1–5 ms each)
  │   · ANN search: user embedding → nearest item embeddings
  │   · "people who bought X also bought…" (co-occurrence)
  │   · trending in the user's region; new items to explore
  ▼
~1,000 candidates
  │ ranking: a model scores each (user, item) pair using features
  │   from the feature store → predicted click/purchase probability
  ▼
~100 scored
  │ re-ranking: business rules, diversity, dedupe, ads/sponsored slots
  ▼
20 shown
```

**Embeddings: where the vectors come from**
A **two-tower model** learns a user tower (history, profile) and an item tower (title, category, attributes, image) so that users end up close to items they engage with. Item embeddings are computed in batch and indexed with approximate nearest-neighbour search (HNSW); the user embedding is computed at request time or refreshed every few minutes. Content-based item embeddings (from text and images) also solve **item cold start**: a new product has a vector before anyone has clicked it.

**Feature store**
The ranker needs the same features online (at request time) and offline (for training). A feature store keeps both: a batch pipeline computes slow features (30-day purchase counts) into an offline table and syncs them to a low-latency online store (Redis/DynamoDB); a streaming job updates fast features (items viewed in this session). Using the same definitions for both avoids **training/serving skew**, a classic source of models that look good offline and fail in production.

**Serving path**
```text
request ─► recs service ─► candidate sources (parallel, with timeouts)
                        ─► feature store (batch get for ~1,000 items)
                        ─► ranking model service (GPU/CPU, batched)
                        ─► re-rank rules ─► cache result per user for minutes
```
If ranking times out, fall back to the candidates' own order; if everything fails, show popular items. A recommendation page must never be empty.

**Evaluation**
- Offline: recall@k for candidate generation, nDCG/AUC for ranking, on held-out interaction logs.
- Online: A/B tests on click-through, conversion and long-term metrics (retention), because offline gains often don't translate.
- Watch for feedback loops: the system only learns from what it showed, so reserve a little traffic for exploration.

**Why not one model over all 10M items?** A ranking model scores a batch of ~1,000 candidates in tens of milliseconds (tens of microseconds per item); at that rate 10M items would take minutes of compute per request. The funnel spends cheap computation on many items and expensive computation on few.

**Semantic search variant:** replace "user embedding" with "query embedding", combine ANN results with BM25 keyword results ([Searching: choices and trade-offs](ai-engg.md#searching-choices-and-trade-offs)), then rank with relevance and business signals — the same funnel.
