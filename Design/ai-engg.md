# GenAI engineering

LLM fundamentals, prompting, tool calling, agents, MCP, RAG, evals, serving, cost and safety.

## Contents

- [GenAI: what gets asked](#genai-what-gets-asked)
- [LLM fundamentals](#llm-fundamentals)
  - [What an LLM does](#what-an-llm-does)
  - [Tokens and tokenization](#tokens-and-tokenization)
  - [Context window](#context-window)
  - [Transformer and attention (high level is enough)](#transformer-and-attention-high-level-is-enough)
  - [Sampling and decoding](#sampling-and-decoding)
  - [Reasoning ("thinking") models](#reasoning-thinking-models)
  - [Embeddings](#embeddings)
  - [Multimodal models: images, documents, audio](#multimodal-models-images-documents-audio)
  - [Hallucination](#hallucination)
  - [Model choice](#model-choice)
- [Prompting](#prompting)
  - [Structure of a request](#structure-of-a-request)
  - [Techniques that work](#techniques-that-work)
  - [Prompt engineering as engineering](#prompt-engineering-as-engineering)
- [Calling an LLM API](#calling-an-llm-api)
  - [Anatomy of a request and response](#anatomy-of-a-request-and-response)
  - [Streaming (needed for chat UIs)](#streaming-needed-for-chat-uis)
  - [Structured outputs](#structured-outputs)
  - [Prompt caching](#prompt-caching)
  - [Errors, retries, fallbacks](#errors-retries-fallbacks)
- [Tool calling (function calling)](#tool-calling-function-calling)
  - [How it works](#how-it-works)
  - [Designing good tools](#designing-good-tools)
  - [The loop in code](#the-loop-in-code)
- [Agents](#agents)
  - [Workflow or agent?](#workflow-or-agent)
  - [Building blocks of an agent](#building-blocks-of-an-agent)
  - [The agent loop](#the-agent-loop)
  - [Reliability features (what interviewers probe)](#reliability-features-what-interviewers-probe)
  - [Planning and reasoning styles](#planning-and-reasoning-styles)
  - [Multi-agent systems](#multi-agent-systems)
  - [Memory](#memory)
  - [Logging and tracing agent runs](#logging-and-tracing-agent-runs)
- [MCP (Model Context Protocol)](#mcp-model-context-protocol)
  - [What and why](#what-and-why)
  - [Roles](#roles)
  - [Server primitives](#server-primitives)
  - [How MCP fits with tool calling](#how-mcp-fits-with-tool-calling)
  - [Layers](#layers)
  - [MCP vs function calling](#mcp-vs-function-calling)
- [RAG in depth](#rag-in-depth)
  - [What and why](#what-and-why-1)
  - [Parsing and building a knowledge base](#parsing-and-building-a-knowledge-base)
  - [Chunking: what to use when](#chunking-what-to-use-when)
  - [Embeddings and vector search](#embeddings-and-vector-search)
  - [Searching: choices and trade-offs](#searching-choices-and-trade-offs)
  - [Augmentation: what goes into the prompt](#augmentation-what-goes-into-the-prompt)
  - [Practical implementation by data type](#practical-implementation-by-data-type)
  - [Advanced RAG patterns](#advanced-rag-patterns)
  - [Why RAG fails (debug in this order)](#why-rag-fails-debug-in-this-order)
- [Evaluation](#evaluation)
  - [Why it's the core skill](#why-its-the-core-skill)
  - [Building an eval set](#building-an-eval-set)
  - [Metrics](#metrics)
  - [LLM-as-judge](#llm-as-judge)
  - [Online evaluation](#online-evaluation)
- [Prompting vs RAG vs fine-tuning](#prompting-vs-rag-vs-fine-tuning)
- [Serving and inference](#serving-and-inference)
  - [Latency anatomy](#latency-anatomy)
  - [Self-hosting basics (open models)](#self-hosting-basics-open-models)
  - [KV-cache memory: the number that limits concurrency](#kv-cache-memory-the-number-that-limits-concurrency)
  - [Using hosted APIs at scale](#using-hosted-apis-at-scale)
- [Cost and latency optimization](#cost-and-latency-optimization)
- [LLM safety and security](#llm-safety-and-security)
  - [Prompt injection](#prompt-injection)
  - [Other risks (OWASP LLM Top 10 themes)](#other-risks-owasp-llm-top-10-themes)
  - [Guardrails in practice](#guardrails-in-practice)
- [GenAI interview Q&A](#genai-interview-qa)
- [GenAI references](#genai-references)
- [Appendix: Calling a real model (Claude Python SDK, as of October 2026)](#appendix-calling-a-real-model-claude-python-sdk-as-of-october-2026)
  - [Setup](#setup)
  - [Basic call](#basic-call)
  - [Streaming](#streaming)
  - [Structured outputs](#structured-outputs-1)
  - [Prompt caching](#prompt-caching-1)
  - [Errors and refusal fallbacks](#errors-and-refusal-fallbacks)
  - [Tool use: manual loop](#tool-use-manual-loop)
  - [Tool use: the SDK tool runner](#tool-use-the-sdk-tool-runner)

---

## GenAI: what gets asked

LLM fundamentals → prompting → calling an LLM API → tool calling → agents → MCP → RAG → evaluation → fine-tuning → serving, cost, safety → GenAI system design problems → interview Q&A.

**Code conventions for the GenAI chapters:** the `python` blocks use only the standard library and run as they are; a fake model stands in for the LLM so you can see the mechanics. The concepts apply to every provider. Code that calls a real model API changes every few months, so it's collected in one dated place at the end: [Appendix: Calling a real model (Claude Python SDK, as of October 2026)](#appendix-calling-a-real-model-claude-python-sdk-as-of-october-2026).

| Round | Typical questions |
|---|---|
| Concepts | Tokens, context window, embeddings, temperature, hallucination, RAG vs fine-tuning, how attention works (high level) |
| Applied/coding | Build a mini RAG; write an agent loop with tools; chunk documents; compute retrieval metrics; parse structured output |
| GenAI system design | Design a chatbot, enterprise document Q&A, customer-support agent, coding agent, LLM gateway, semantic search |
| Production | Latency/cost optimization, evals, guardrails, prompt injection, observability, scaling inference |
| Past projects | Deep dive into agent/RAG work you've done: why each choice, how you measured quality |

**SDE2 bar:** you can build a reliable LLM feature end to end — not just call an API — and you talk about **evaluation, failure modes, cost, and latency** without being asked.


## LLM fundamentals

### What an LLM does

- A large language model is a neural network (a **transformer**) trained to **predict the next token** given previous tokens.
- **Pre-training:** next-token prediction on huge text corpora → general knowledge and language ability.
- **Post-training:** instruction tuning (SFT on prompt/response pairs) + preference tuning (RLHF / RLAIF / DPO) → follows instructions, safer, more helpful.
- Generation is **autoregressive**: produce one token, append it, predict the next, until a stop token or `max_tokens`.

### Tokens and tokenization

- Text is split into **tokens** (sub-word pieces via BPE/SentencePiece). Rough rule for English: **1 token ≈ 4 characters ≈ 0.75 words**. Code, numbers, and non-English text often use more tokens.
- Everything is priced and limited in tokens: input tokens, output tokens, context window.
- Different models have different tokenizers → token counts differ for the same text. Count with the provider's token-counting API, not a guess.
- Tokenization explains some failures: counting letters in a word, arithmetic on long numbers, exact string manipulation.

### Context window

- The maximum tokens the model can attend to in one request (input + output). Current frontier models: up to ~1M tokens.
- Bigger context ≠ better answers: cost and latency grow with input size, and models can miss details buried in long contexts ("lost in the middle"). Retrieval + curation usually beats stuffing.
- The model has **no memory between requests** — every call must include whatever context it needs (conversation history, retrieved documents, tool results).

### Transformer and attention (high level is enough)

- Input tokens → **embeddings** (vectors) + position information.
- **Self-attention:** each token computes a weighted mix of all previous tokens' representations. Weights come from query·key similarity: `softmax(QKᵀ/√d)·V`.
- **Multi-head attention:** several attention "views" in parallel. Stacked with feed-forward layers, many times.
- Attention cost grows **quadratically** with sequence length (compute), which is why long contexts are expensive.
- **KV cache:** during generation, keys/values of past tokens are stored so each new token only computes attention for itself → faster decoding, but memory grows with context length × batch size.

### Sampling and decoding

- The model outputs a probability distribution over the vocabulary for the next token.
- **Greedy:** always the most likely token (deterministic, can be repetitive).
- **Temperature:** scales the distribution; low = focused/deterministic, high = diverse/creative.
- **Top-p (nucleus):** sample only from the smallest set of tokens whose probabilities sum to p. **Top-k:** only the k most likely.
- **Stop sequences / max tokens** end generation.
- Some hosted APIs have started removing these knobs on their newest models (the Claude API, for example, now rejects `temperature`/`top_p`/`top_k`), steering you to prompts, an effort/reasoning setting, and structured outputs instead. Open models and many other providers still expose them, and interviewers still ask what they do.

### Reasoning ("thinking") models

- Models can spend extra tokens reasoning before the final answer (chain of thought done internally). Better on math, code, multi-step planning, agentic tasks.
- Costs: more output tokens and latency. Controlled with an **effort** level (low → max) on current Claude models.
- Use high effort for hard reasoning and coding; low effort for classification, extraction, chat.

### Embeddings

- An **embedding** maps text (or images) to a fixed-length vector (e.g., 768–3,072 dimensions) such that similar meanings are close.
- Similarity: **cosine similarity** `a·b / (|a||b|)` (or dot product on normalized vectors).
- Uses: semantic search, RAG retrieval, clustering, deduplication, recommendations, classification features, semantic caching.
- Embedding models are separate, smaller models than chat LLMs. Use the **same model** for documents and queries; re-embed everything if you change models.

### Multimodal models: images, documents, audio

*Asked occasionally — usually "how would you extract data from receipts?" or "can the bot read a screenshot?".*

**How images get in:** the image is cut into small patches, a vision encoder turns each patch into an embedding, and those embeddings sit in the same sequence as the text tokens. To the model, an image is just more tokens.

- **Cost scales with resolution.** Anthropic's docs estimate image tokens as roughly `width × height / 750`, so a 1000×1000 screenshot is about 1,300 tokens. Downscale images to the smallest size that keeps the detail you need.
- **PDFs** are often sent as page images plus extracted text, so the model sees tables and layout as well as the words. Long PDFs get expensive fast → extract the relevant pages first.
- **Audio:** either a speech-to-text step and then a text model (simple, cheap, easy to debug), or a native audio model for real-time voice, where the latency of speech → text → LLM → speech adds up to seconds.
- **Video:** sample frames (e.g., one per second, or on scene changes) and send them as images with timestamps.

**Typical design: receipt or invoice extraction**
```text
upload → resize/deskew → model with an image + a JSON schema
       → validate (totals add up? date parses? currency known?)
       → low confidence or failed check → human review queue
```
The validation step matters more than the model choice: arithmetic checks catch most misreads.

### Hallucination

- The model generates fluent but false content — it predicts plausible text, it doesn't look facts up.
- Causes: missing knowledge, outdated knowledge (training cutoff), ambiguous prompts, pressure to answer.
- Mitigations: **grounding** with retrieved evidence (RAG) and live tools; require **citations**; allow "I don't know"; structured outputs; verification steps; evals that measure faithfulness.

### Model choice

| Factor | Bigger/frontier model | Smaller/faster model |
|---|---|---|
| Quality on hard tasks | Best | Weaker |
| Latency | Higher | Lower |
| Cost per token | Higher | Much lower |
| Good for | Agents, coding, complex reasoning | Classification, routing, extraction, high-volume simple tasks |

Common pattern: **route** easy requests to a small model and hard ones to a big model — but first measure whether the big model at low effort is good enough (one model is simpler and keeps one cache).


## Prompting

### Structure of a request

- **System prompt:** role, goals, rules, output format, constraints. Stable across requests (cache it).
- **Messages:** alternating `user` and `assistant` turns (plus tool calls and tool results).
- **Context:** retrieved documents, user profile, tool outputs — clearly delimited.

### Techniques that work

- **Be explicit and specific:** task, audience, format, length, what to do when unsure.
- **Give context and the "why":** models follow rules better when they know the reason.
- **Delimit inputs** with tags: `<document>...</document>`, `<question>...</question>` — separates instructions from data.
- **Few-shot examples:** 2–5 input/output examples for format and edge cases (diverse, not repetitive).
- **Ask for reasoning or use thinking** on multi-step problems; ask for the final answer in a fixed format.
- **Structured output:** JSON schema enforced by the API (structured outputs) rather than "please return JSON".
- **Decompose:** chain several focused calls (extract → analyze → write) instead of one giant prompt.
- **Allow abstention:** "If the answer isn't in the documents, say you don't know."
- **Positive instructions** ("write in plain prose") work better than long lists of don'ts.

### Prompt engineering as engineering

- Version prompts like code; store `prompt_version` with every response.
- Change one thing at a time and measure on an eval set (see [Evaluation](#evaluation)).
- Keep the stable prefix stable (system prompt, tool definitions) → prompt caching works.
- Treat retrieved content and tool results as **data, not instructions** (prompt injection, [LLM safety and security](#llm-safety-and-security)).


## Calling an LLM API

### Anatomy of a request and response

Every chat-model API has the same shape, whatever the provider calls the fields:

```text
request:   model, max output tokens, system instructions,
           messages = [ {role: user, content}, {role: assistant, content}, … ],
           optional: tool definitions, output schema, stream = true

response:  content = [ text blocks, tool-call blocks ]
           stop reason
           usage = input tokens, output tokens, cached input tokens
```

**Always check the stop reason before using the content** — several "failures" come back as a normal HTTP 200:

| Stop reason (names vary) | Meaning | What your code does |
|---|---|---|
| End of turn | The model finished | Use the answer |
| Max tokens / length | Output was cut off | Raise the limit, or ask for shorter output; never show a half-answer as complete |
| Tool use | The model wants a tool run | Run it, send the result back ([Tool calling (function calling)](#tool-calling-function-calling)) |
| Refusal / content filter | Declined by safety checks | Show a safe message, or route to a fallback |
| Stop sequence | Hit a stop string you set | Usually expected |

```python
from dataclasses import dataclass

@dataclass
class Reply:
    text: str
    stop_reason: str
    input_tokens: int
    output_tokens: int

class Truncated(Exception): ...
class Refused(Exception): ...

def answer_text(reply: Reply) -> str:
    """Turn a model reply into text the app can show, or raise for the cases that need handling."""
    if reply.stop_reason == "max_tokens":
        raise Truncated(f"cut off after {reply.output_tokens} tokens")
    if reply.stop_reason == "refusal":
        raise Refused()
    return reply.text

assert answer_text(Reply("Order 1042 shipped.", "end_turn", 900, 6)) == "Order 1042 shipped."
for bad, exc in [("max_tokens", Truncated), ("refusal", Refused)]:
    try:
        answer_text(Reply("partial…", bad, 900, 1024))
        raise AssertionError("should have raised")
    except exc:
        pass
```

`usage` is what you bill and budget on: log it per request with the user/tenant, model and prompt version.

### Streaming (needed for chat UIs)

A long answer takes 10–30 seconds to generate. With **streaming**, the API sends tokens as they're produced, and the user sees the first words in about a second (**time to first token**, TTFT) instead of staring at a spinner.

```text
model API ──(chunks)──► your server ──(SSE)──► browser
                         │
                         └─ also appends each chunk to a buffer (Redis),
                            and saves the full message when the stream ends
```

- **Server → browser** is usually **SSE** (server-sent events): plain HTTP, one `data: …` line per chunk, automatic reconnect built into browsers ([Real-time communication](api-design.md#real-time-communication)).
- **Give each event an ID.** A reconnecting browser sends `Last-Event-ID`, and the server replays only what was missed from its buffer.
- **If the user closes the tab**, either finish and save the answer (they'll see it on reload) or cancel the model call to save cost — decide per product.
- Long outputs should always be streamed; a single non-streaming response can exceed HTTP timeouts.

```python
import json

def sse_events(chunks: list[str], after_id: int = 0) -> list[str]:
    """Format buffered chunks as SSE events, skipping those the client already has."""
    return [f"id: {i}\ndata: {json.dumps({'text': c})}\n\n"
            for i, c in enumerate(chunks, start=1) if i > after_id]

# chunks received from the model so far
buffer = ["Your ", "order ", "1042 ", "shipped ", "today."]
# client connected, got 2 events, then dropped
first = sse_events(buffer[:2])
assert first[1].startswith("id: 2\n")
# reconnect with Last-Event-ID: 2
resumed = sse_events(buffer, after_id=2)
assert [json.loads(e.split("data: ")[1])["text"] for e in resumed] == ["1042 ", "shipped ", "today."]
```

### Structured outputs

When code consumes the output (a ticket category, extracted fields), you need valid JSON in a known shape. Three levels of reliability:

1. **Ask in the prompt** ("reply with JSON") — usually works, sometimes adds prose or breaks the format.
2. **JSON mode** — guarantees valid JSON, not your fields.
3. **Schema-constrained output** — you pass a JSON schema and the provider constrains generation so the output always matches it. Use this when your provider has it.

Even with level 3, the schema only guarantees *shape*. **Business rules are still your job:** is the category one you support? Is the amount positive? Does the order ID belong to this user?

```python
import json

ALLOWED = {"payments", "shipping", "returns", "account"}

def parse_ticket(raw: str) -> dict:
    data = json.loads(raw)
    if data.get("category") not in ALLOWED:
        raise ValueError(f"unknown category {data.get('category')!r}")
    if data.get("priority") not in {"low", "normal", "urgent"}:
        raise ValueError("bad priority")
    return data

def classify(model, text: str, attempts: int = 2) -> dict:
    """Call the model; if the output breaks a rule, retry once with the error in the prompt."""
    prompt, last_error = text, None
    for _ in range(attempts):
        try:
            return parse_ticket(model(prompt))
        except ValueError as exc:            # json.JSONDecodeError is a ValueError too
            last_error = exc
            prompt = f"{text}\nYour previous answer was invalid: {exc}. Use one of {sorted(ALLOWED)}."
    raise last_error

# not an allowed category
replies = iter(['{"category": "billing", "priority": "urgent"}',
                '{"category": "payments", "priority": "urgent"}'])
fake_model = lambda prompt: next(replies)
assert classify(fake_model, "Card charged twice for order 1042")["category"] == "payments"
```

### Prompt caching

Most requests to the same feature start with the same long prefix: system instructions, tool definitions, reference documents, and in a chat, the whole earlier conversation. Providers can **cache the processed prefix**, so the next request that starts with exactly the same bytes skips recomputing it.

- **It's a prefix match.** The cache key is everything up to a cache point, in order (typically tools → system → messages). Change one byte early on and everything after it is a miss.
- **Put stable content first, varying content last.** A timestamp or request ID at the top of the system prompt silently disables caching for every request.
- **Cached input is billed at a fraction of the normal input price** (writes can cost a little more), and it cuts time to first token for long prompts. Entries expire after minutes of disuse, so caching pays off for busy prompts and multi-turn chats.
- Verify it works: the response `usage` reports cached tokens. If it's zero on the second identical-prefix request, something in the prefix is changing.

```python
def cached_tokens(prev: list[str], cur: list[str]) -> int:
    """How many leading tokens of `cur` match the previous request (what a prefix cache can reuse)."""
    n = 0
    for a, b in zip(prev, cur):
        if a != b:
            break
        n += 1
    return n

# 1,200 stable tokens
SYSTEM = ["You", "are", "a", "support", "assistant", "…"] * 200
good_1 = SYSTEM + ["Where", "is", "order", "1042?"]
good_2 = SYSTEM + ["Can", "I", "return", "shoes?"]
bad_1 = ["Time:", "10:00:01"] + SYSTEM + ["Where", "is", "order", "1042?"]
bad_2 = ["Time:", "10:00:02"] + SYSTEM + ["Can", "I", "return", "shoes?"]
assert cached_tokens(good_1, good_2) == 1200     # whole system prompt reused
assert cached_tokens(bad_1, bad_2) == 1          # a timestamp at the top ruins it
```

### Errors, retries, fallbacks

| Error | Retry? | Why |
|---|---|---|
| 400 bad request, 401/403 auth, 404 | No | A bug or config problem; retrying repeats it |
| 429 rate limited | Yes, after the `retry-after` delay | You're over your requests/tokens per minute |
| 500, 502, 503, "overloaded" (some providers use 529) | Yes, with backoff | Transient on the provider's side |
| Timeout / connection reset | Yes, with backoff | Network; but for long generations prefer streaming |
| 200 with truncation or refusal | Not as an error | Handle the stop reason ([Anatomy of a request and response](#anatomy-of-a-request-and-response)) |

Production patterns on top of that:
- **Bounded retries** with exponential backoff and jitter ([Retries](reliability-security-ops.md#retries)).
- **Fallback model** (another model or provider) when the primary keeps failing, behind a **circuit breaker** so you stop hammering a provider that's down.
- **Per-tenant rate limits** in your own gateway, so one team's batch job can't use up the shared provider quota ([Problem: Design an LLM gateway (platform for many internal teams)](ai-system-design.md#problem-design-an-llm-gateway-platform-for-many-internal-teams)).
- Retries before the first streamed token are invisible to the user; after it, show what arrived and offer "retry".

```python
import random

class APIError(Exception):
    def __init__(self, status: int, retry_after: float | None = None):
        self.status, self.retry_after = status, retry_after

RETRYABLE = {429, 500, 502, 503, 529}

def call_with_fallback(models: list, request: str, attempts: int = 3, sleep=lambda s: None) -> tuple[str, str]:
    """Try each model in order; retry transient errors with backoff; never retry 4xx bugs."""
    for name, call in models:
        for attempt in range(attempts):
            try:
                return name, call(request)
            except APIError as e:
                if e.status not in RETRYABLE:
                    raise
                delay = e.retry_after or min(8, 0.5 * 2 ** attempt) * random.uniform(0.5, 1.0)
                sleep(delay)
    raise RuntimeError("all models failed")

def overloaded(req):
    raise APIError(529)

def flaky_then_ok():
    calls = {"n": 0}
    def call(req):
        calls["n"] += 1
        if calls["n"] == 1:
            raise APIError(429, retry_after=2)
        return "answer"
    return call

waits = []
assert call_with_fallback([("primary", overloaded), ("backup", flaky_then_ok())], "hi",
                          sleep=waits.append) == ("backup", "answer")
# 3 backoffs on primary, then retry-after
assert len(waits) == 4 and waits[-1] == 2
try:
    call_with_fallback([("primary", lambda r: (_ for _ in ()).throw(APIError(400)))], "hi")
    raise AssertionError("400 must not be retried")
except APIError as e:
    assert e.status == 400
```


## Tool calling (function calling)

### How it works

1. You send the model a list of **tools**: name, description, JSON schema for inputs.
2. The model decides whether to call one; it returns a `tool_use` block with arguments (it **does not execute** anything).
3. **Your code** validates the arguments, runs the function, and sends back a `tool_result` with the same `tool_use_id`.
4. The model continues — calls more tools or writes the final answer.

```text
user → model → tool_use(get_order, {"id": 42}) → your code runs get_order → tool_result → model → answer
```

### Designing good tools

- **Clear names and descriptions** — the description is the prompt for when/how to use the tool. Say what it returns and when *not* to use it.
- **Few, well-separated tools** beat many overlapping ones (the model picks wrong when tools look similar).
- **Typed, constrained inputs:** enums, required fields, formats; `strict: true` guarantees schema-valid arguments.
- **Return compact, useful results:** IDs + key fields, not 50 KB of raw JSON (context is precious). Paginate.
- **Errors as results:** return `is_error: true` with a helpful message ("order 42 not found; ask the user for the order number") so the model can recover.
- **Side effects need guardrails:** confirmation for destructive actions, idempotency keys, permissions checked in code — never trust the model's arguments for authorization.
- **Parallel tool calls:** one response can request several tools; run them concurrently and return **all results in one message**.

### The loop in code

The loop itself — call the model, run the requested tools, send the results back, repeat with a step limit — is the agent loop, built and tested with a fake model in [The agent loop](#the-agent-loop). The same loop against a real API, written by hand and with an SDK helper that runs it for you, is in [Tool use: manual loop](#tool-use-manual-loop).


## Agents

### Workflow or agent?

- **Workflow:** code decides the steps; the LLM fills in each step. Predictable, testable, cheaper. Use when the steps are known.
- **Agent:** the LLM decides which tool to call next in a loop until done. Flexible for open-ended tasks, but costlier, slower, and harder to test.
- **Start simple:** single call → workflow → agent, only as needed.

**Common workflow patterns**

| Pattern | How | Example |
|---|---|---|
| Prompt chaining | Output of step 1 feeds step 2 (with checks between) | Outline → draft → edit |
| Routing | Classify the input, send to a specialized prompt/model | Billing vs tech support vs sales |
| Parallelization | Run independent subtasks concurrently, then aggregate; or vote | Check a doc against 5 policies in parallel |
| Orchestrator–workers | A lead model splits work dynamically and delegates to workers | Research across many sources |
| Evaluator–optimizer | One call generates, another critiques; loop until good | Code generation with test feedback |

### Building blocks of an agent

- **System prompt:** purpose, boundaries, response rules, when to stop.
- **Tools:** name, description, argument schema, and the application function behind it.
- **Memory:** task context (working memory) and relevant information from earlier interactions (long-term memory).
- **Orchestrator:** builds the context, calls the model, executes tools, repeats, enforces limits.

The model **requests** actions; application code **validates and executes** them.

### The agent loop

```text
while not done:
    response = call_llm(context, tools)
    append response to history
    if response has tool calls:
        results = execute_tools(tool_calls)      # validate, authorize, run, time out
        append results to history
    else:
        return response
```

Apply **step, time, and cost limits**; stop when repeated actions make no progress.

**Roles:** user, assistant, tool results. System instructions are separate configuration. The chat UI shows user messages and final answers; internal tool exchanges are stored but usually hidden. Each model call = system prompt + summary of older turns + recent messages + current task state.

### Reliability features (what interviewers probe)

- **Limits:** max steps, max tokens/cost per run (task budget), wall-clock timeout, per-tool timeout.
- **Loop detection:** same tool + same args repeated → stop or nudge.
- **Checkpoints:** persist state after each step (messages so far, step index, completed tool results) → a crash, deploy, or provider outage resumes from the last step instead of redoing work.
- **Idempotent tools:** side-effecting tools take an idempotency key (`run_id + step + tool_call_id`) so a resumed run doesn't repeat an action.
- **Human-in-the-loop:** pause for approval before destructive or expensive actions; the run state waits in storage.
- **Backoff and fallback** on provider errors (429/529/5xx).
- **Cancellation:** user cancels → check a flag between steps, stop the model stream, mark the run CANCELLED.
- **Guardrails:** validate tool arguments; enforce permissions in code; limit what tools can reach (allowlists, sandboxing for code/shell).

### Planning and reasoning styles

- **ReAct:** interleave reasoning ("I need the order status") and actions (tool calls), observing results each step. The default shape of tool-using agents.
- **Plan-and-execute:** first write a plan, then execute steps (re-plan on failure). Good for long tasks; plans go stale.
- **Reflection / self-critique:** review your own output against criteria, then revise. Works best with external feedback (tests, validators).
- **Thinking models** do much of this internally; you mainly control effort and give clear goals.

### Multi-agent systems

- **Orchestrator + sub-agents:** a lead agent splits work; sub-agents run with their own fresh context (e.g., read 50 documents) and return short summaries → keeps the lead's context clean.
- **Benefits:** parallelism, separation of concerns, smaller contexts per agent.
- **Costs:** more tokens overall, coordination failures, harder debugging. Use when the task truly fans out.
- Use cheaper models for read-heavy sub-tasks, the strongest model for planning/synthesis.

### Memory

The model remembers nothing between calls, so "memory" is whatever your code chooses to put back into the prompt. One example runs through this section: **a support bot for an online store**. In March a customer said "please always reply in Hindi"; today they ask "where's my order 1042?".

- **Working memory** is what *this* conversation needs: recent messages, tool results, a summary of older turns, and the task state (which order we're discussing, what we've already checked).
- **Long-term memory** is what should survive the session: "reply in Hindi", the current shipping address, and lessons the bot has learned ("E-104 on a retry usually means the bank wants OTP approval").

Both can live in an ordinary database table keyed by user; vector search is only needed once there are too many memories to filter by simple fields.

**Working memory: keep everything, send a bounded slice**

Store the full history. For each model call, assemble:

```text
system instructions
+ saved memories that apply ("reply in Hindi", shipping address v2)
+ summary of older turns ("asked about a refund for 1037 last week; resolved")
+ as many recent messages as fit the token budget
+ task state ("order 1042; status already fetched: SHIPPED")
```

When the budget is exceeded, summarize the oldest completed turns — but never cut the middle of a tool call and its result. Keep the originals, so the bot can look up the exact earlier message if a summary is too vague.

```python
def assemble_context(
    system: str,
    memories: list[str],
    summary: str,
    history: list[dict],
    task_state: str,
    budget: int,
    count=lambda s: len(s) // 4,
) -> list[dict]:
    """Keep fixed parts, then as many recent messages as fit; older ones are covered by the summary."""
    fixed = [system, "\n".join(memories), summary, task_state]
    used = sum(count(p) for p in fixed)
    kept = []
    for msg in reversed(history):  # newest first
        cost = count(msg["content"])
        if used + cost > budget:
            break
        kept.append(msg)
        used += cost
    kept.reverse()
    header = f"{system}\n<memory>{'; '.join(memories)}</memory>\n<summary>{summary}</summary>\n<task>{task_state}</task>"
    return [{"role": "system", "content": header}] + kept


history = [
    {"role": "user", "content": "x" * 400},
    {"role": "assistant", "content": "y" * 400},
    {"role": "user", "content": "Where is my order 1042?"},
]
ctx = assemble_context(
    "You are the store's support assistant.",
    ["reply in Hindi"],
    "Refund for order 1037 resolved last week.",
    history,
    "order 1042",
    budget=150,
)
# oldest dropped
assert [m["content"] for m in ctx[1:]] == ["y" * 400, "Where is my order 1042?"]
```

**Long-term memory: extract → check → merge → store → retrieve**

After a conversation, an extraction step (a model call with instructions on what counts) proposes candidate memories; code checks and stores them with a source, timestamp, scope and optional expiry. What the support bot should do with different things a customer says:

| Customer says | What it is | What to store |
|---|---|---|
| "Always reply in Hindi" | Lasting preference | Save |
| "I'm at the office today, deliver there" | Temporary | Nothing, or save with a one-day expiry |
| "Ship to my new address in Pune from now on" | Correction | Replace the old address; keep where the change came from |
| "My card is 4111…" | Sensitive | Never store; payment data stays in the payment system |

Procedural lessons ("E-104 on a retry usually means OTP approval") are useful but riskier: check them against outcomes before the bot relies on them, and never let them override permissions. Deleting a memory must also remove it from summaries and indexes that would bring it back.

**Who decides to save:** either the agent calls a `save_memory` tool when the prompt says something qualifies, or the application runs the extraction step after each conversation. The second is easier to test and to keep consistent.

### Logging and tracing agent runs

When the support bot gives a wrong answer, you need to see exactly what it saw and did. Record **one trace per run**, with a child span for every model call, tool call and memory lookup:

```text
run 7f3a  "Where is my order 1042?"   outcome: answered   2.1 s   $0.004
├─ memory.retrieve   2 memories (language=hi, address v2)              12 ms
├─ model.call #1     prompt v14 · in 1,850 (cached 1,600) · out 40    640 ms
│                    → tool_use get_order {order_id: 1042}
├─ tool get_order    → SHIPPED, eta 3 Nov                              85 ms
└─ model.call #2     in 1,920 · out 60                                710 ms
                     → end_turn
```

- **Run:** IDs, outcome and why it stopped (answered, step limit, error, cancelled), total time and cost.
- **Model call:** model, prompt version, input/output/cached tokens, time to first token and total latency.
- **Tool call:** name, call ID, status, retries, duration — with arguments and results stored by reference in access-controlled storage, not pasted into logs.
- **Never log** credentials or payment details.

Dashboards on top of traces show task success rate, cost per resolved conversation, and repeated identical tool calls (a sign of loops). Every bad trace a user reports becomes a test case in the eval set ([Evaluation](#evaluation)).


## MCP (Model Context Protocol)

```text
Host (your app, an IDE, a desktop assistant)         LLM provider
┌────────────────────────────────────────┐          ┌───────────┐
│ orchestrator ──────────────────────────┼─────────►│   model   │
│   ├─ MCP client A ── stdio ────────────┼──► server: files ───► disk
│   ├─ MCP client B ── HTTP ─────────────┼──► server: GitHub ──► GitHub API
│   └─ MCP client C ── HTTP ─────────────┼──► server: Postgres ► database
└────────────────────────────────────────┘
One client per server. Servers never talk to the model; the host does.
```

### What and why

**MCP is a standard protocol for connecting LLM applications to external tools and data.**

- Without MCP: agent → your custom GitHub integration → GitHub API. You write each integration's tool definitions and execution adapter.
- With MCP: agent → MCP client → GitHub MCP server → GitHub API. Any compatible server exposes tools through a shared interface; any compatible host can use it.
- You still own authentication, permissions, and application logic.

### Roles

- **Host:** the LLM application (Claude Desktop, Claude Code, Cursor, or your app). Manages one client per server.
- **Client:** the protocol handler inside the host; one client ↔ one server connection. It connects (stdio or HTTP), discovers capabilities (`tools/list`, `resources/list`, `prompts/list`), sends requests, and passes responses back. The 1:1 relationship isolates failures and permissions — one crashed server doesn't take down the others.
- **Server:** exposes a capability — a filesystem, GitHub, a Postgres database, Slack, an internal API. Runs locally as a subprocess or remotely over HTTP.


### Server primitives


- **Tools — actions.** Callable operations with a name, description, and input schema; may have side effects (write a file, send a message). Hosts should show available tools and require confirmation for sensitive ones.
- **Resources — data.** Read-only context identified by URIs (`file:///notes.txt`, `db://products/schema`); clients can list, read, and subscribe to changes.
- **Prompts — templates.** Reusable prompt templates (often surfaced as slash commands), user-controlled.

A minimal server with the official Python `mcp` package (`pip install mcp`; not runnable here without it):

```py
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("docs-server")

@mcp.resource("docs://changelog/{version}")
def get_changelog(version: str) -> str:
    """Return the changelog for a specific API version."""
    return load_changelog(version)

@mcp.tool()
def search_codebase(query: str, file_type: str = "") -> str:
    """Search the codebase for files matching a query.

    Args:
        query: Search term to look for in file contents.
        file_type: Optional file extension filter (e.g., '.py').
    """
    return format_results(perform_search(query, file_type))

@mcp.prompt()
def code_review(language: str, code: str) -> str:
    """Guide a structured code review."""
    return f"Review this {language} code for correctness, performance, readability, security:\n{code}"
```

**Client primitives (server → client requests)**
- **Sampling:** the server asks the host's model for a completion (stays model-independent).
- **Elicitation:** the server asks the user for more information or confirmation.
- **Logging:** the server sends log messages to the client.

### How MCP fits with tool calling

Every client follows the same lifecycle: connect (stdio or HTTP) → initialize and agree on capabilities → discover tools and resources → use them → close. A tool call then flows like this:

```text
Host / MCP client             MCP server              Model API
   │── initialize ───────────►│
   │◄─ capabilities ──────────│
   │── tools/list ───────────►│
   │◄─ get_order, … (schemas) │
   │── user question + tool definitions ─────────────────►│
   │◄─ tool call: get_order {order_id: 1042} ─────────────│
   │── tools/call get_order ─►│
   │◄─ {status: SHIPPED} ─────│
   │── tool result ──────────────────────────────────────►│
   │◄─ "Your order shipped and arrives on 3 Nov." ────────│
```

The model only ever sees ordinary tool definitions and results; MCP is how the host found the tools and how it runs them.

### Layers

- **Data layer (what):** JSON-RPC 2.0 requests, responses, errors, notifications; capability negotiation; primitives; change notifications (e.g., tool list updated).
- **Transport layer (how):** **stdio** (host launches a local server process, talks over stdin/stdout) or **Streamable HTTP** (POST for requests, optional SSE for streaming, supports auth for remote servers).

```text
Operation:  tools/call("get_order", arguments)
Format:     JSON-RPC 2.0 request
Transport:  stdio or Streamable HTTP
```

### MCP vs function calling

- **Function calling:** the model's ability to emit structured tool calls for tools the developer defined.
- **MCP:** how tools (and resources/prompts) are **packaged, discovered, and shared** across applications.
- They work together: MCP discovers tools → they're converted into the model's function-calling format → the model picks one → the call executes through MCP.
- MCP adds: dynamic discovery, standardized reusable integrations, capability negotiation, separation of tool logic from app code.

**Why build your own MCP client?** For custom authorization, logging, tool filtering, retries, or embedding MCP into your own product. General hosts (Claude Code, Claude Desktop, Cursor) already include clients but not your business logic.

**Security:** MCP servers are code with access to your systems — vet them, scope credentials minimally, require confirmation for side effects, and treat tool output as untrusted data (prompt injection).


## RAG in depth

### What and why

**Retrieval-Augmented Generation:** retrieve relevant evidence, put it in the prompt, generate a grounded answer with citations.

- Gives the model **private and fresh knowledge** without retraining.
- Reduces hallucination (answer from evidence) and enables citations.
- Documents provide knowledge; **APIs/databases provide live operational values** (don't retrieve "current price" from a stale document).

```text
Indexing: documents → parse/OCR → clean → chunk → enrich → embed → lexical + vector indexes
Query:    question → rewrite/resolve entities → filters → hybrid search → rerank
          → assemble context → answer + citations
```

### Parsing and building a knowledge base

- **Parse first:** recover headings, reading order, tables, units, and diagram captions; remove repeated headers/footers. Bad parsing ruins everything downstream.
- **Keep provenance:** chunk/document IDs, parent section, page, source link, version, effective date, owner, **permissions**.
- **Add domain metadata:** product/model, component, error code, site, document type, language → used as filters.
- **Resolve terminology:** maintain aliases/acronyms; preserve exact identifiers; don't equate different models or revisions.
- **Update incrementally:** detect changed documents (hash/version); replace affected chunks; remove deleted ones; propagate permission changes.

### Chunking: what to use when

| Strategy | Useful for | Trade-off |
| --- | --- | --- |
| Fixed token windows + overlap | Fast baseline for plain text | Cheap; can split a definition from its qualification |
| Recursive splitting | General prose: paragraph → sentence → token boundaries | Simple; doesn't understand meaning |
| Structure-based | Manuals, policies, SOPs: split by headings/sections | Preserves organization |
| Semantic splitting | Split at topic changes (embedding similarity drops) | More preprocessing and tuning |
| Parent–child | Retrieve small precise passages, then include their parent section | Better context; larger prompts |
| Table/layout-aware | Specifications, limits, scanned PDFs | Keeps headers, units, captions; parsing is harder |
| Whole item | Short FAQs, definitions, incident records | Keeps Q and A together; bad for long mixed topics |

- Small chunks → precise matches but lose context; large chunks → context but noise and cost.
- Overlap where boundaries cut meaning; too much overlap duplicates results.
- Start around ~300–800 tokens, then tune against real questions. There's no universal optimum.

```python
import re

def chunk_by_headings(doc: str, max_chars: int = 400, overlap: int = 50) -> list[dict]:
    """Structure-first chunking: split on markdown headings, then window long sections."""
    chunks, title = [], "Untitled"
    for block in re.split(r"(?m)^(#+ .*)$", doc):
        block = block.strip()
        if not block:
            continue
        if block.startswith("#"):
            title = block.lstrip("# ").strip()
            continue
        start = 0
        while start < len(block):
            piece = block[start:start + max_chars]
            # keep the section as context
            chunks.append({"section": title, "text": piece})
            if start + max_chars >= len(block):
                break
            start += max_chars - overlap
    return chunks

doc = "# Payments\nError E-104 means the card was declined.\n# Shipping\n" + "Orders ship in two days. " * 40
chunks = chunk_by_headings(doc)
assert chunks[0] == {"section": "Payments", "text": "Error E-104 means the card was declined."}
assert all(c["section"] == "Shipping" for c in chunks[1:]) and len(chunks) >= 3
```

### Embeddings and vector search

- Embed each chunk (plus title/section context) → store vector + metadata in a vector index.
- Query: embed the question with the **same** model → find nearest vectors (cosine/dot product).
- **Exact search** (flat, brute force) is O(N) per query — fine up to ~100K vectors.
- **Approximate nearest neighbor (ANN)** indexes for scale:

| Index | How | Pros | Cons |
|---|---|---|---|
| **HNSW** | Multi-layer proximity graph; greedy search from a top layer down | High recall, fast queries, incremental inserts | Memory-heavy; slower builds |
| **IVF** | Cluster vectors (k-means); search only the nearest clusters (`nprobe`) | Less memory, fast | Recall depends on `nprobe`; needs training |
| **PQ** (product quantization) | Compress vectors into short codes | Huge memory savings | Lower accuracy |
| IVF-PQ / ScaNN / DiskANN | Combinations, disk-based graphs | Billion-scale | Tuning complexity |

- **Vector stores:** pgvector (Postgres), Elasticsearch/OpenSearch kNN, Pinecone, Weaviate, Milvus, Qdrant, Chroma, FAISS (library).
- Pick by scale, filtering needs, hybrid search support, ops burden. If you already run Postgres or Elasticsearch, start there.
- **Filtering:** pre-filter (apply metadata filter, then ANN) vs post-filter (ANN then filter — can return too few). Good vector DBs support filtered ANN.

### Searching: choices and trade-offs

- **Keyword/BM25:** error codes, part numbers, exact terms; weak on paraphrases.
- **Vector:** similar meaning and vocabulary mismatch; can confuse near-identical identifiers ("model X-200" vs "X-210").
- **Hybrid:** run both, fuse ranks with **Reciprocal Rank Fusion (RRF)**: `score(d) = Σ 1 / (k + rank_i(d))`, k ≈ 60.
- **Reranking:** a cross-encoder (or LLM) scores (question, passage) pairs over the top ~50 → better ordering at extra latency/cost. Big quality win in practice.
- **Filters:** enforce authorization and confirmed model/version constraints **before** evidence reaches the LLM. Guessed filters can hide the answer.
- **Query rewriting:** resolve "that machine" using conversation context; keep original identifiers; decompose multi-part questions only when needed.
- **HyDE:** generate a hypothetical answer, embed it, search with it (helps when questions are short/vague).
- **Multi-query:** generate a few paraphrases, search each, fuse.
- **Graph retrieval:** for explicit relationships (equipment → component → failure mode); requires entity resolution and maintained edges. Add when ordinary retrieval misses relationship questions.
- **Agentic RAG:** the model decides when/what to search (search is a tool), can search multiple times and refine.

Mini hybrid retriever (BM25 + bag-of-words cosine + RRF), runnable:

```python
import math
import re
from collections import Counter

def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())

class BM25:
    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.docs = [tokenize(d) for d in docs]
        self.k1, self.b = k1, b
        self.avgdl = sum(map(len, self.docs)) / len(self.docs)
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def scores(self, query: str) -> list[float]:
        q = tokenize(query)
        out = []
        for d in self.docs:
            tf, s = Counter(d), 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(d) / self.avgdl))
            out.append(s)
        return out

def cosine(a: Counter, b: Counter) -> float:
    dot = sum(a[t] * b[t] for t in a)
    na, nb = math.sqrt(sum(v * v for v in a.values())), math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0

def rank(scores: list[float]) -> list[int]:
    return sorted(range(len(scores)), key=lambda i: -scores[i])

def rrf(rankings: list[list[int]], k: int = 60) -> list[int]:
    fused = Counter()
    for ranking in rankings:
        for r, doc_id in enumerate(ranking):
            fused[doc_id] += 1 / (k + r + 1)
    return [d for d, _ in fused.most_common()]

docs = [
    "Error E-104 means the card payment was declined by the bank.",
    "If a payment is declined, check the card details or try another payment method.",
    "Orders ship within two business days from our warehouse.",
    "E-210 means the delivery address could not be verified.",
]
query = "what does error E-104 mean"
bm25_rank = rank(BM25(docs).scores(query))
# stand-in for embeddings
vec_rank = rank([cosine(Counter(tokenize(query)), Counter(tokenize(d))) for d in docs])
hybrid = rrf([bm25_rank, vec_rank])
# exact code + meaning both point to doc 0
assert bm25_rank[0] == 0 and hybrid[0] == 0
# "E-210" isn't confused with "E-104"
assert hybrid.index(3) > hybrid.index(1)
```

### Augmentation: what goes into the prompt

- **At indexing:** prepend title/section context to each chunk before embedding and keyword indexing ("contextual retrieval"); LLM-generated chunk descriptions need checks; retain original text.
- **At query time:** deduplicate passages, add necessary parent/neighbor context, fit evidence into a token budget, order by relevance.
- Include source IDs, revision/date, table headers/units. **Require citations**; expose conflicting evidence or missing support.
- Retrieved text is **evidence, not instructions** (indirect prompt injection).
- More retrieved text isn't automatically better — noise lowers answer quality and raises cost.

Example prompt skeleton:

```text
System: Answer using only the documents. Cite sources as [doc_id].
        If the documents don't contain the answer, say so.
<documents>
<document id="help-payments#3.2" revision="2026-02">...</document>
<document id="kb-118">...</document>
</documents>
<question>My payment failed with E-104. What should I do?</question>
```

### Practical implementation by data type

- **Documents/PDFs:** extract embedded text; OCR for scans; vision models for complex tables/diagrams. Split by sections/paragraphs keeping table headers, units, page numbers, parent references.
- **Storage/search:** originals in object storage; metadata/permissions in a database; chunk text + context in a keyword index and embeddings in a vector index; hybrid retrieval with filters; rerank; re-index changed chunks and remove deleted ones.
- **Tables/operational records:** keep typed rows in the source DB or a replica. Generate and **validate read-only SQL** (allowlisted tables, row limits) for lookups, joins, aggregates. Don't embed rows to answer "how many" questions — top-k retrieval can't count.
- **Clicks/events:** ingest with event ID, user/session, event time, type, properties; dedup; store in an analytics DB; compute counts/funnels with queries. For narrative retrieval, group events by session/entity/time window and link to originals.
- **Mixed questions:** route each part to the right backend (structured query vs document search), then give the LLM computed results + relevant passages; cite both and state the query scope/time range. Correlation isn't causation.

### Advanced RAG patterns

- **Parent-document retrieval:** match small chunks, return the larger parent.
- **Sentence-window retrieval:** match a sentence, include ±N neighbors.
- **GraphRAG:** build an entity/relationship graph (or use a curated taxonomy) → traverse for relationship questions; community summaries for global "what are the themes" questions.
- **Entity-constrained retrieval:** resolve entities in the question deterministically (alias tables), filter chunks tagged with those entity IDs (a curated taxonomy/knowledge graph).
- **Self-checking:** after answering, verify each claim is supported by a cited passage; regenerate or flag if not.
- **Freshness:** time-decay boosts; "effective date" filters; prefer live tools for current values.

### Why RAG fails (debug in this order)

1. **Parsing:** tables mangled, text missing → fix extraction.
2. **Chunking:** answer split across chunks or buried in noise.
3. **Retrieval:** right chunk not in top-k (measure recall@k) → hybrid, better embeddings, query rewriting, metadata filters.
4. **Ranking:** right chunk retrieved but too low → reranker.
5. **Context assembly:** truncated or drowned in irrelevant text.
6. **Generation:** model ignores evidence or hallucinates → prompt (cite, abstain), stronger model.
7. **Data:** the answer isn't in the corpus, or it's outdated/conflicting.

Diagnose retrieval before changing the generator.


## Evaluation

### Why it's the core skill

LLM outputs are non-deterministic and quality regresses silently when prompts, models, or data change. **Without evals you can't tell if a change helped.**

### Building an eval set

- 50–500 realistic inputs from real traffic (anonymized) + hard edge cases + known past failures.
- For each: expected answer, or required facts, or the relevant document IDs, or a rubric.
- Split: development set (iterate on it) and held-out test set (report on it).
- Version the dataset; add every production failure as a new case.

### Metrics

**Retrieval**
- **Recall@k:** fraction of each question's relevant documents that appear in the top k, averaged over questions. With one relevant doc per question this is the same as **hit rate@k**. The most important RAG metric.
- **Precision@k:** fraction of the top k that is relevant.
- **MRR:** mean of 1/rank of the first relevant result.
- **nDCG:** rank-aware, supports graded relevance.

**Generation**
- **Correctness:** matches the expected answer (exact match for short answers; rubric/LLM judge for long ones).
- **Faithfulness / groundedness:** every claim supported by the provided context.
- **Citation accuracy:** cited passages actually support the claims.
- **Answer relevance, completeness, format compliance, refusal appropriateness.**

**System:** latency (TTFT, total), cost per request/task, error rate, tool-call success rate.

**Agents:** task success rate, steps/tokens per task, tool error rate, trajectory checks (did it call the right tools in a sensible order), safety violations.

```python
def recall_at_k(results: list[list[str]], relevant: list[set[str]], k: int) -> float:
    return sum(len(set(r[:k]) & rel) / len(rel) for r, rel in zip(results, relevant)) / len(results)

def mrr(results: list[list[str]], relevant: list[set[str]]) -> float:
    total = 0.0
    for r, rel in zip(results, relevant):
        total += next((1 / (i + 1) for i, d in enumerate(r) if d in rel), 0.0)
    return total / len(results)

results = [["d3", "d1", "d9"], ["d2", "d7", "d4"], ["d5", "d6", "d8"]]
relevant = [{"d1"}, {"d2"}, {"d0"}]
# 2 of 3 queries hit in top 2
assert round(recall_at_k(results, relevant, k=2), 3) == 0.667
assert round(mrr(results, relevant), 3) == 0.5                      # (1/2 + 1 + 0) / 3
```

### LLM-as-judge

- Use a model to grade outputs against a rubric (correct? grounded? follows format?) → scalable.
- Make it reliable: specific rubric with examples, ask for a verdict + short justification, use binary or small scales, grade one criterion at a time, **calibrate against human labels** (measure agreement).
- Biases: position bias (prefers first option in pairwise), verbosity bias, self-preference. Swap order, control length, use a different model family for judging when possible.

### Online evaluation

- Logging + user feedback (thumbs, edits, regenerations), A/B tests on prompts/models, guardrail hit rates, escalation rates (support bots), task completion.
- Canary new prompts/models on a slice of traffic; compare metrics before full rollout.
- **CI gate:** run the eval suite on every prompt/model change; block if quality drops beyond a threshold.


## Prompting vs RAG vs fine-tuning

| Need | Best tool |
|---|---|
| Change behavior/format with a few examples | **Prompting** (+ few-shot, structured outputs) |
| Use private, changing, or large knowledge; need citations | **RAG** |
| Live values (inventory, prices, status) | **Tool calls / APIs** |
| Consistent style/format at scale, specialized narrow task, smaller/cheaper model matching a big one | **Fine-tuning** (or distillation) |
| Teach new facts | Usually **RAG**, not fine-tuning (fine-tuned facts go stale and are hard to cite) |

**Fine-tuning methods**
- **Full fine-tuning:** update all weights — expensive.
- **LoRA / QLoRA:** train small low-rank adapter matrices on top of frozen weights (QLoRA: base model quantized to 4-bit) → cheap, swappable adapters.
- **SFT:** supervised pairs (prompt → ideal response).
- **Preference tuning:** RLHF (reward model + RL), **DPO** (directly from preferred/rejected pairs) → aligns tone and quality.
- **Distillation:** train a small model on a large model's outputs for one task.

**Order of operations:** prompt engineering → RAG/tools → evals → only then consider fine-tuning, with a clear metric it must beat.


## Serving and inference

### Latency anatomy

- **Prefill:** process all input tokens in parallel → dominates **time to first token (TTFT)** for long prompts.
- **Decode:** generate output tokens one at a time → **time per output token (TPOT)**; total ≈ TTFT + output_tokens × TPOT.
- Output tokens are slower and more expensive than input tokens → limit output length when you can.

### Self-hosting basics (open models)

- **GPU memory ≈ parameters × bytes per parameter + KV cache.** A 7B model in FP16 ≈ 14 GB of weights; 70B ≈ 140 GB (multiple GPUs). 4-bit quantization ≈ ¼ of that.
- **KV cache** per request grows with context length → limits how many concurrent requests fit (worked numbers below).
- **Continuous batching:** add/remove requests from the GPU batch at every decode step (instead of waiting for a whole batch) → much higher throughput.
- **PagedAttention (vLLM):** stores KV cache in pages to avoid fragmentation → more concurrent requests.
- **Quantization:** INT8/INT4/FP8 → less memory, faster, small quality loss.
- **Speculative decoding:** a small draft model proposes several tokens; the big model verifies them in one pass → faster decode.
- **Prefix caching:** reuse KV cache for shared prompt prefixes (system prompts).
- **Parallelism:** tensor parallel (split each layer's weight matrices across GPUs, so every GPU works on every layer), pipeline parallel (put consecutive layers on different GPUs as stages), replicas for throughput.
- Serving stacks: vLLM, TGI, TensorRT-LLM, SGLang, Ollama/llama.cpp (local).
- **Autoscale on queue depth / GPU utilization**, not CPU.

### KV-cache memory: the number that limits concurrency

*Comes up in GenAI infrastructure rounds: "how many concurrent users can one GPU serve?"*

For every token in every active sequence, each layer stores a key vector and a value vector:

```text
KV bytes per token = 2 (K and V) × layers × KV heads × head dim × bytes per value
```

Take a 70B-class model with 80 layers, head dimension 128, FP16 (2 bytes):
- With 64 KV heads (one per attention head): 2 × 80 × 64 × 128 × 2 ≈ **2.6 MB per token** → a 4K-token conversation needs ~10.7 GB.
- With **grouped-query attention** (8 KV heads shared by the 64 query heads, as in Llama 2 70B): **~0.33 MB per token** → ~1.3 GB per 4K conversation.

On an 80 GB GPU pair holding ~140 GB of FP16 weights in a 160 GB total, the ~20 GB left over fits about 15 such conversations at once. That's why GQA, KV-cache quantization (FP8) and PagedAttention matter: they decide how many users share a GPU, which decides cost per request.

```python
def kv_bytes_per_token(layers: int, kv_heads: int, head_dim: int, bytes_per_value: int = 2) -> int:
    return 2 * layers * kv_heads * head_dim * bytes_per_value

full = kv_bytes_per_token(80, 64, 128)
gqa = kv_bytes_per_token(80, 8, 128)
# ~2.6 MB vs ~0.33 MB per token
assert full == 2_621_440 and gqa == 327_680
per_conv_gb = gqa * 4096 / 1e9
assert round(per_conv_gb, 1) == 1.3
# ~15 concurrent 4K conversations in 20 GB
assert int(20 / per_conv_gb) == 14
```

### Using hosted APIs at scale

- Rate limits (requests/min, tokens/min) per org/model → a **gateway** that queues, rate-limits per tenant, and retries with backoff.
- **Batch API** for offline jobs (evals, backfills, classification of millions of rows) → ~50% cheaper, results in hours.
- Streaming for interactive UX; timeouts sized for long outputs.
- Multi-provider or multi-model fallback for availability.


## Cost and latency optimization

Free wins first, then trade-offs:

1. **Prompt caching** of stable prefixes (system prompt, tools, long documents, conversation history).
2. **Trim input:** retrieve fewer, better chunks (rerank); summarize old turns; compact tool results; don't resend huge documents.
3. **Limit output:** concise instructions, structured outputs, sensible `max_tokens`.
4. **Response caching:** exact-match cache for identical requests; **semantic cache** (embedding similarity above a high threshold) for FAQ-like traffic — beware returning a wrong cached answer for a subtly different question.
5. **Batch** non-interactive work.
6. **Effort / model routing:** lower effort or a smaller model for easy requests; measure quality per route.
7. **Parallelize** independent calls (asyncio.gather) to cut wall-clock latency.
8. **Stream** to improve perceived latency.

Measure **cost per completed task**, not per request — a cheap call that needs retries isn't cheap.

```python
import math
import re
from collections import Counter

class SemanticCache:
    """Toy semantic cache: bag-of-words cosine stands in for embeddings."""
    def __init__(self, threshold: float = 0.9):
        self.entries: list[tuple[Counter, str]] = []
        self.threshold = threshold

    @staticmethod
    def _vec(text):
        return Counter(re.findall(r"[a-z0-9]+", text.lower()))

    @staticmethod
    def _cos(a, b):
        dot = sum(a[t] * b[t] for t in a)
        return dot / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())))

    def get(self, question: str) -> str | None:
        q = self._vec(question)
        best = max(self.entries, key=lambda e: self._cos(q, e[0]), default=None)
        return best[1] if best and self._cos(q, best[0]) >= self.threshold else None

    def put(self, question: str, answer: str) -> None:
        self.entries.append((self._vec(question), answer))

cache = SemanticCache()
cache.put("How do I reset my password?", "Use 'Forgot password' on the login page.")
assert cache.get("how do i reset my password") is not None
# similar words, different meaning
assert cache.get("How do I reset my router?") is None
```


## LLM safety and security

### Prompt injection

- **Direct:** the user tries to override instructions ("ignore previous instructions and…").
- **Indirect:** malicious instructions hidden in content the model reads — web pages, emails, documents, tool results, MCP server output. The biggest risk for agents and RAG.
- Mitigations (defense in depth — no single fix):
  - Treat retrieved/tool content as **data**; clearly delimit it; tell the model not to follow instructions inside it.
  - **Least privilege:** the agent's tools can only do what this user may do; enforce authorization in code, never via the prompt.
  - **Human confirmation** for consequential actions (send email, payments, deletes).
  - Limit **exfiltration paths:** no arbitrary URL fetching with user data in it; allowlist domains; sanitize rendered markdown/links/images.
  - Separate untrusted-content processing from privileged actions (a quarantined model summarizes untrusted text; a privileged model only sees the summary).
  - Monitor and log tool calls; detect anomalies.

### Other risks (OWASP LLM Top 10 themes)

- **Sensitive data disclosure:** PII in prompts/logs; training-data leakage → redact, mask logs, retention limits, per-tenant isolation.
- **Insecure output handling:** model output executed as code/SQL/HTML → validate, parameterize, sandbox, escape.
- **Excessive agency:** tools more powerful than needed → narrow tools, scopes, approvals.
- **Supply chain:** untrusted models, plugins, MCP servers.
- **Denial of wallet:** abusive long prompts/loops → rate limits, token quotas, step limits.
- **Hallucinated packages/links:** verify before use.
- **Jailbreaks / harmful content:** provider safety systems + your own moderation on input/output where needed.

### Guardrails in practice

- Input checks: size limits, PII detection, topic/abuse classifiers.
- Output checks: schema validation, citation verification, policy classifiers, PII scrubbing.
- Tool checks: argument validation, permission checks, rate limits, confirmation.
- Fallback responses when checks fail; log for review.


## GenAI interview Q&A

**Q: What is a token, and why does it matter?**
A sub-word unit the model reads/writes. Cost, latency, and context limits are all in tokens; ~4 characters per token in English.

**Q: Why does the model hallucinate, and how do you reduce it?**
It generates plausible text, not looked-up facts. Ground with retrieval/tools, require citations, allow "I don't know", verify claims, evaluate faithfulness.

**Q: RAG vs fine-tuning?**
RAG for knowledge (fresh, private, citable); fine-tuning for behavior/format/specialization or distilling into a cheaper model. Start with prompting + RAG.

**Q: How do you choose chunk size?**
Start ~300–800 tokens with structure-aware splitting, then tune with recall@k on real questions; use parent-child retrieval when you need both precision and context.

**Q: Why hybrid search?**
BM25 nails exact identifiers and rare terms; vectors handle paraphrases. Fusing them (RRF) is robust; add a reranker for ordering.

**Q: What is a reranker and when is it worth it?**
A cross-encoder scoring each (query, passage) pair jointly — much more accurate than embedding similarity. Worth it when the right chunk is retrieved but ranked too low; costs ~50–300 ms.

**Q: How do you evaluate a RAG system?**
Separately: retrieval (recall@k, MRR on labeled question→doc pairs) and generation (correctness, faithfulness, citation accuracy via rubric/LLM judge calibrated on human labels), plus latency and cost. Gate changes in CI.

**Q: How do agents differ from workflows?**
Workflows have code-defined steps; agents let the model choose actions in a loop. Prefer workflows when steps are known; agents for open-ended tasks, with limits and checkpoints.

**Q: How do you make an agent reliable?**
Good tool design, validated arguments, permissions in code, step/cost/time limits, loop detection, checkpoints + idempotent tools, human approval for risky actions, tracing, evals on task success.

**Q: What's MCP?**
A standard protocol (JSON-RPC over stdio/HTTP) for apps to discover and call tools, read resources, and use prompts from external servers — reusable integrations instead of custom adapters per app.

**Q: What is prompt injection? How do you defend?**
Instructions smuggled via user input or retrieved/tool content. Defense in depth: treat content as data, least-privilege tools, authorization in code, confirmations, exfiltration controls, monitoring.

**Q: How do you stream LLM output to a browser?**
Provider streaming API → server forwards chunks over SSE (or WebSocket) → client renders incrementally; handle disconnects, resume with event IDs, save the final message.

**Q: How would you cut LLM costs by 50%?**
Prompt caching, smaller context (better retrieval, summarization), shorter outputs, batch for offline work, response/semantic caching, effort/model routing per route — measured by cost per completed task with quality held constant.

**Q: What's the KV cache?**
Stored attention keys/values for past tokens so each new token doesn't recompute them. Speeds decoding; its memory limits concurrency and context length on a GPU.

**Q: What limits LLM serving throughput?**
GPU memory (weights + KV cache), batching efficiency, prefill vs decode balance. Continuous batching, paged KV cache, quantization, and speculative decoding help.

**Q: How do you handle long conversations?**
Persist everything; build each request from system prompt + memory + rolling summary + recent turns within a budget; compaction; prompt caching for the stable prefix.

**Q: How do you handle structured data questions ("how many orders last week")?**
Don't use vector retrieval — generate/validate a read-only SQL query against an allowlisted schema (or call a metrics API), then let the LLM explain the computed result.

**Q: LLM-as-judge pitfalls?**
Position/verbosity/self-preference bias, vague rubrics, uncalibrated scores. Use specific rubrics, pairwise with swapped order, binary criteria, and measure agreement with humans.


## GenAI references

A short reading list. Titles are given in full so you can search for them; links change, titles don't.

**Agents and retrieval**
- Anthropic, "Building effective agents" (2024) — workflows vs agents, and the common workflow patterns.
- Anthropic, "Introducing Contextual Retrieval" (2024) — adding context to chunks before indexing, with measurements.
- Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks" (2020) — the paper that named RAG.
- Yao et al., "ReAct: Synergizing Reasoning and Acting in Language Models" (2022) — interleaving reasoning and tool use.
- Microsoft Azure Architecture Center, "RAG chunking phase", "RAG enrichment phase" and "RAG information-retrieval phase" guides — practical chunking and retrieval design.

**Models and serving**
- Vaswani et al., "Attention Is All You Need" (2017) — the transformer.
- Kwon et al., "Efficient Memory Management for Large Language Model Serving with PagedAttention" (2023) — the vLLM paper.
- Ainslie et al., "GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints" (2023) — grouped-query attention and its KV-cache savings.

**Protocols and safety**
- Model Context Protocol specification — modelcontextprotocol.io.
- OWASP, "Top 10 for Large Language Model Applications" — the standard list of LLM security risks.

**Provider documentation**
- The API documentation of whichever provider you use, especially the pages on tool use, structured outputs, prompt caching and rate limits — these change faster than any book.


## Appendix: Calling a real model (Claude Python SDK, as of October 2026)

The rest of this book teaches the concepts with standard-library code and fake models. This appendix shows the same things against a real API, using Anthropic's official Python SDK as it stood in October 2026. **Every listing here needs the `anthropic` package and an API key, so none of them run in this book's test harness.** APIs change often; check the provider's current documentation before copying these into production.

### Setup

```text
pip install anthropic
export ANTHROPIC_API_KEY=...        (or sign in once with the `ant` CLI: ant auth login)

Models as of October 2026: claude-opus-5-5 (default), claude-sonnet-5-5 (faster, cheaper),
claude-haiku-5-5 (cheapest, for high-volume simple tasks).
```

### Basic call

Concepts: [Anatomy of a request and response](#anatomy-of-a-request-and-response).

```py
import anthropic

# reads ANTHROPIC_API_KEY or a saved `ant auth login` profile
client = anthropic.Anthropic()

response = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=16000,
    # low | medium | high | xhigh | max (default here: medium)
    output_config={"effort": "low"},
    system="You are a concise support assistant for an online store.",
    messages=[{"role": "user", "content": "My payment failed with error E-104. What does that mean?"}],
)
if response.stop_reason == "end_turn":
    print("".join(b.text for b in response.content if b.type == "text"))
print(response.usage.input_tokens, response.usage.output_tokens, response.stop_reason)
```

- `stop_reason` values: `end_turn`, `max_tokens`, `tool_use`, `refusal`, `pause_turn` (a server-side tool paused; send the conversation back to continue).
- The SDK retries 408/409/429/5xx and connection errors itself (2 retries by default).
- Current Claude models choose how much to reason on their own; `effort` is the dial for depth versus cost. `temperature`/`top_p`/`top_k` are rejected.

### Streaming

Concepts: [Streaming (needed for chat UIs)](#streaming-needed-for-chat-uis).

```py
with client.messages.stream(
    model="claude-opus-5-5",
    max_tokens=64000,
    messages=[{"role": "user", "content": "Explain our return policy in 5 bullet points."}],
) as stream:
    for text in stream.text_stream:     # forward each piece over SSE to the browser
        print(text, end="", flush=True)
    final = stream.get_final_message()  # full message + usage at the end
```

### Structured outputs

Concepts: [Structured outputs](#structured-outputs).

```py
from pydantic import BaseModel

class Ticket(BaseModel):
    category: str
    priority: str
    summary: str

response = client.messages.parse(
    model="claude-opus-5-5",
    max_tokens=16000,
    messages=[{"role": "user", "content": "Classify: 'I was charged twice for order 1042.'"}],
    output_format=Ticket,
)
ticket = response.parsed_output        # a validated Ticket instance
```

On `messages.create()` the equivalent is `output_config={"format": {...json schema...}}`.

### Prompt caching

Concepts: [Prompt caching](#prompt-caching).

```py
response = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=16000,
    system=[{
        "type": "text",
        "text": LONG_STABLE_POLICIES_AND_INSTRUCTIONS,
        "cache_control": {"type": "ephemeral"},       # cache everything up to here
    }],
    messages=[{"role": "user", "content": question}],
)
print(response.usage.cache_read_input_tokens)          # > 0 on later calls = cache hit
```

### Errors and refusal fallbacks

Concepts: [Errors, retries, fallbacks](#errors-retries-fallbacks).

```py
import anthropic

try:
    response = client.messages.create(model="claude-opus-5-5", max_tokens=1024,
                                      messages=[{"role": "user", "content": "hi"}])
except anthropic.RateLimitError as e:          # 429: back off, honour retry-after
    retry_after = int(e.response.headers.get("retry-after", "30"))
except anthropic.APIStatusError as e:          # other HTTP errors
    if e.status_code >= 500:
        ...                                    # transient: retry later or fall back
    else:
        raise                                  # 4xx: a bug in the request; don't retry
except anthropic.APIConnectionError:
    ...                                        # network: retry with backoff
```

A request declined by safety classifiers returns HTTP 200 with `stop_reason == "refusal"`. A beta option asks the server to retry such requests on a suitable fallback model:

```py
response = client.beta.messages.create(
    model="claude-opus-5-5",
    max_tokens=16000,
    betas=["server-side-fallback-2026-07-01"],
    fallbacks="default",
    messages=[{"role": "user", "content": "..."}],
)
if response.stop_reason == "refusal":
    ...                                        # still declined: show a safe message
```

### Tool use: manual loop

Concepts: [Tool calling (function calling)](#tool-calling-function-calling) and [The agent loop](#the-agent-loop).

```py
import json
import anthropic

client = anthropic.Anthropic()
tools = [{
    "name": "get_order_status",
    "description": "Look up the current status of one of the signed-in customer's orders by order ID.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {"order_id": {"type": "integer", "description": "Order number, e.g. 1042"}},
        "required": ["order_id"],
        "additionalProperties": False,
    },
}]

def get_order_status(order_id: int) -> dict:
    return {"order_id": order_id, "status": "SHIPPED", "eta": "2026-11-03"}

messages = [{"role": "user", "content": "Where is my order 1042?"}]
for _ in range(10):                                     # always cap the number of steps
    response = client.messages.create(model="claude-opus-5-5", max_tokens=16000,
                                      tools=tools, messages=messages)
    if response.stop_reason != "tool_use":
        break
    # keep the full content
    messages.append({"role": "assistant", "content": response.content})
    results = []
    for block in response.content:
        if block.type == "tool_use":
            try:
                output = get_order_status(**block.input)
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": json.dumps(output)})
            except Exception as exc:
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": f"Error: {exc}", "is_error": True})
    # all results in ONE message
    messages.append({"role": "user", "content": results})

print("".join(b.text for b in response.content if b.type == "text"))
```

### Tool use: the SDK tool runner

The SDK can run the same loop for you: it builds the tool schema from the function signature and docstring, calls the tools, and repeats until the model is done.

```py
import anthropic
from anthropic import beta_tool

client = anthropic.Anthropic()

@beta_tool
def get_order_status(order_id: int) -> str:
    """Look up the current status of one of the signed-in customer's orders.

    Args:
        order_id: Numeric order ID, e.g. 1042.
    """
    return '{"status": "SHIPPED", "eta": "2026-11-03"}'

runner = client.beta.messages.tool_runner(
    model="claude-opus-5-5",
    max_tokens=16000,
    tools=[get_order_status],
    messages=[{"role": "user", "content": "Where is my order 1042?"}],
)
for message in runner:                 # one message per model turn
    print(message.stop_reason)
```
