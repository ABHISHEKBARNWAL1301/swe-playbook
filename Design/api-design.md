# API design

REST, gRPC, GraphQL, pagination, idempotency, versioning and real-time APIs.

## Contents

- [API design](#api-design-1)
  - [REST](#rest)
  - [gRPC](#grpc)
  - [GraphQL](#graphql)
  - [Real-time communication](#real-time-communication)
  - [Voice and video: WebRTC in five minutes](#voice-and-video-webrtc-in-five-minutes)
  - [Pagination](#pagination)
  - [Idempotency](#idempotency)
  - [Other API concerns](#other-api-concerns)
  - [API design in practice: versioning and shapes](#api-design-in-practice-versioning-and-shapes)

---

## API design

An API is a contract between a client and a server. Interviewers check three things: can you design clean endpoints, do you know what each protocol is good and bad at, and do you handle the real-world problems (retries, caching, large lists, real-time updates).

Running example for this whole section: a **food-ordering app** with users, restaurants, menus and orders.

### REST

#### What REST actually is

REST is a style of using HTTP the way it was designed:
- **Resources** are things, identified by URLs: `/orders/42` is order 42.
- You act on them with **HTTP methods**: `GET /orders/42` reads it, `DELETE /orders/42` cancels it.
- The server sends a **representation** (usually JSON) of the resource.
- **Stateless:** each request carries everything needed (auth token, IDs). The server doesn't remember earlier requests from this client → any server behind the load balancer can handle any request.

#### Designing the endpoints

| Action | Endpoint | Notes |
|---|---|---|
| List restaurants near me | `GET /v1/restaurants?lat=12.97&lng=77.59&cuisine=south-indian&sort=-rating` | Filters and sort are query params, not new URLs |
| Get one restaurant | `GET /v1/restaurants/7` | |
| Get its menu | `GET /v1/restaurants/7/menu-items` | Nested because menu items belong to a restaurant |
| Place an order | `POST /v1/orders` | Body has restaurant_id + items. Not `/restaurants/7/orders/create` — no verbs in URLs |
| Get my order | `GET /v1/orders/42` | Top-level, not `/users/9/restaurants/7/orders/42` — keep nesting to one level |
| Cancel an order | `POST /v1/orders/42/cancel` or `PATCH /v1/orders/42 {"status": "CANCELLED"}` | Actions that aren't plain CRUD are fine as a sub-resource "command" |
| My order history | `GET /v1/users/me/orders?status=DELIVERED&limit=20&cursor=…` | |

Rules of thumb: plural nouns, no verbs in paths (except command sub-resources), lowercase with hyphens, IDs in the path, everything optional in the query string.

#### HTTP methods: safe, idempotent, cacheable

- **Safe** = doesn't change anything on the server.
- **Idempotent** = doing it twice leaves the server in the same state as doing it once. This decides whether a client can **retry blindly** after a timeout.

| Method | Use | Safe | Idempotent | Example of "twice" |
|---|---|---|---|---|
| GET | Read | Yes | Yes | Reading order 42 twice changes nothing |
| PUT | Replace the whole resource | No | **Yes** | `PUT /users/9/address {...}` twice → same address stored |
| PATCH | Change some fields | No | Depends | `{"status": "CANCELLED"}` twice → same; `{"op": "increment"}` twice → not |
| DELETE | Remove | No | **Yes** | Second delete finds nothing; end state is the same (may return 404) |
| POST | Create / run a command | No | **No** | `POST /orders` twice → **two orders**. Needs an idempotency key ([Idempotency](#idempotency)) |

#### Status codes, in context

```text
POST /v1/orders            → 201 Created, Location: /v1/orders/42
POST /v1/orders (async)    → 202 Accepted (work queued; poll /v1/orders/42 for status)
GET /v1/orders/42          → 200 OK  |  404 Not Found  |  403 Forbidden (not your order)
GET with valid ETag        → 304 Not Modified (see caching below)
Missing/expired token      → 401 Unauthorized (really "unauthenticated")
Body fails validation      → 400 Bad Request or 422 Unprocessable Entity
Seat/stock already taken   → 409 Conflict
Version check failed       → 412 Precondition Failed
Too many requests          → 429 Too Many Requests + Retry-After: 30
Bug on our side            → 500 ;  upstream down → 502/503 ;  upstream too slow → 504
```

#### A full request and response

```http
POST /v1/orders HTTP/1.1
Host: api.food.example
Authorization: Bearer eyJhbGciOi...
Content-Type: application/json
Idempotency-Key: 6f1c2a9e-4b7d-4f0e-9a51-3c0d2e7b8a10

{"restaurant_id": 7, "items": [{"menu_item_id": 301, "qty": 2}], "address_id": 5}
```

```http
HTTP/1.1 201 Created
Location: /v1/orders/42
Content-Type: application/json

{"id": 42, "status": "PLACED", "total": 49800, "currency": "INR", "created_at": "2025-05-01T12:30:00Z"}
```

#### Errors that clients can act on

```json
{
  "error": {
    "code": "ITEM_UNAVAILABLE",
    "message": "Masala Dosa is no longer available.",
    "details": {"menu_item_id": 301},
    "request_id": "req_8f2c..."
  }
}
```
- `code` is a stable machine-readable string → the app can show the right screen ("remove item from cart?") without parsing English.
- `request_id` lets support find the exact request in logs.

#### Versioning and backward compatibility

- **Non-breaking changes** (no new version needed): add a new endpoint, add an optional request field, add a new response field. Clients must ignore unknown fields.
- **Breaking changes** (need `/v2` or a new field name): remove/rename a field, change a field's type or meaning, make an optional field required, change error codes.
- Path versioning (`/v1/...`) is the simplest to see and route; header versioning keeps URLs clean. Run old and new versions side by side; announce deprecation; measure who still calls v1 before removing it.

#### HTTP caching: how it really works

The fastest request is the one that never reaches your server. HTTP has caching built in, controlled by **response headers**. Caches exist in the browser, in CDNs, and in reverse proxies.

There are two separate ideas:

**1. Freshness: "you may reuse this without asking me for N seconds"**

```http
HTTP/1.1 200 OK
Cache-Control: public, max-age=60
ETag: "a1b2c3"
```

- For 60 seconds after this response, any cache may serve this copy **without contacting the server at all**. Zero network cost.
- `public` = shared caches (CDN) may store it. `private` = only the user's browser may (use for anything user-specific like "my orders").
- `s-maxage=300` = a different lifetime just for shared caches (CDN keeps it 5 min, browser 1 min).
- `no-cache` = you *may* store it, but must **revalidate** before every reuse (doesn't mean "don't cache").
- `no-store` = never store it anywhere (bank statements, tokens).
- `stale-while-revalidate=30` = after expiry, serve the stale copy instantly for up to 30 s while fetching a fresh one in the background.

**2. Validation: "my copy expired — is it still correct?"**

The server tagged the response with an **ETag** — a fingerprint of the content (e.g., a hash of the JSON, or a version number). When the cached copy is stale, the client asks *conditionally*:

```text
Client                                              Server
  │  GET /v1/restaurants/7/menu-items                 │
  │  If-None-Match: "a1b2c3"   ───────────────────►   │  computes current ETag
  │                                                   │  same "a1b2c3"? → nothing changed
  │  ◄───────────────────  304 Not Modified (no body) │
  │  reuse cached body, treat as fresh for another 60 s
  │
  │  …later the menu changes (price update)…
  │  GET … If-None-Match: "a1b2c3"  ───────────────►  │  current ETag is now "d4e5f6"
  │  ◄──────────── 200 OK + new body + ETag "d4e5f6"  │
```

- A **304** still costs a round trip but **no body** → saves bandwidth and server work (no JSON serialization of a big menu).
- `Last-Modified` + `If-Modified-Since` is the older, timestamp-based version of the same idea.
- `Vary: Accept-Language` tells caches to store separate copies per language (otherwise a Hindi user might get the English cached copy).

**ETags also prevent lost updates (optimistic concurrency):**

```http
PUT /v1/restaurants/7/menu-items/301
If-Match: "a1b2c3"
```
If someone else changed the item since you read it, its ETag is different → server replies **412 Precondition Failed** instead of silently overwriting their change.

**What to cache in an API:** public, read-heavy data (restaurant details, menus, product pages) at the CDN with short `max-age` + ETags; user-specific data only with `private`; never cache responses to POST/PUT/DELETE.

Runnable simulation of a client cache talking to a server:

```python
import hashlib
import json

class MenuServer:
    def __init__(self):
        self.menu = {"restaurant": 7, "items": [{"id": 301, "name": "Masala Dosa", "price": 12000}]}
        self.bodies_sent = 0

    def get(self, if_none_match=None):
        body = json.dumps(self.menu, sort_keys=True)
        etag = '"' + hashlib.sha256(body.encode()).hexdigest()[:12] + '"'
        if if_none_match == etag:
            return 304, {"ETag": etag, "Cache-Control": "max-age=60"}, None   # no body
        self.bodies_sent += 1
        return 200, {"ETag": etag, "Cache-Control": "max-age=60"}, body

class CachingClient:
    def __init__(self, server, clock):
        # (etag, body, fresh_until)
        self.server, self.clock, self.entry = server, clock, None

    def get_menu(self):
        now = self.clock()
        if self.entry and now < self.entry[2]:
            return self.entry[1], "served from cache, no request"
        status, headers, body = self.server.get(self.entry[0] if self.entry else None)
        max_age = int(headers["Cache-Control"].split("=")[1])
        if status == 304:
            self.entry = (self.entry[0], self.entry[1], now + max_age)
            return self.entry[1], "revalidated: 304, reused cached body"
        self.entry = (headers["ETag"], body, now + max_age)
        return body, "full 200 response"

now = [0]
server = MenuServer()
client = CachingClient(server, clock=lambda: now[0])
assert client.get_menu()[1] == "full 200 response"
now[0] = 30
assert client.get_menu()[1] == "served from cache, no request"
now[0] = 70                                               # expired, content unchanged
assert client.get_menu()[1] == "revalidated: 304, reused cached body"
server.menu["items"][0]["price"] = 13000                  # price changes
now[0] = 140
body, how = client.get_menu()
assert how == "full 200 response" and '"price": 13000' in body
assert server.bodies_sent == 2                            # 4 reads, only 2 bodies sent
```

### gRPC

#### What it is

**RPC = remote procedure call:** calling a function on another server as if it were local: `order = orders.GetOrder(id=42)`. gRPC is Google's RPC framework.

1. You write the contract once in a `.proto` file:

```protobuf
syntax = "proto3";

service OrderService {
  rpc GetOrder (GetOrderRequest) returns (Order);                     // unary: 1 request → 1 response
  rpc TrackOrder (GetOrderRequest) returns (stream LocationUpdate);   // server streaming
}

message GetOrderRequest { int64 order_id = 1; }
message Order {
  int64 id = 1;
  string status = 2;
  int64 total = 3;
}
message LocationUpdate { double lat = 1; double lng = 2; }
```

2. A code generator creates a typed **client stub** and a **server interface** in each language (Go, Java, Python…).
3. The caller just calls `stub.GetOrder(GetOrderRequest(order_id=42), timeout=0.2)`. The stub serializes, sends over HTTP/2, waits, deserializes.

#### Why it's faster and smaller than JSON

JSON sends field **names** as text every time: `{"id":150,"status":"PLACED"}` = 28 bytes.
Protobuf sends a **field number + type** and a compact value. The field `id = 150` encodes as 3 bytes:

```text
08        → field number 1, wire type "varint"   (1 << 3 | 0)
96 01     → 150 as a varint (7 bits per byte, little-endian groups)
```
Smaller payloads + no text parsing → less CPU and bandwidth, which matters for high-volume service-to-service traffic.

#### The four call types

| Type | Example |
|---|---|
| Unary | `GetOrder(id) → Order` |
| Server streaming | `TrackOrder(id) → stream of locations` (live delivery tracking) |
| Client streaming | `UploadLogs(stream of lines) → summary` |
| Bidirectional | Chat or live collaboration: both sides send whenever they want |

All run over **one HTTP/2 connection** with many concurrent streams (multiplexing) → no per-request connection setup.

#### Things that come up in interviews

- **Deadlines:** every call carries a timeout that propagates downstream (A gives B 200 ms; B passes the remaining budget to C).
- **Schema evolution:** never reuse or renumber a field number; add new fields with new numbers; old clients ignore unknown fields → safe rolling upgrades.
- **Downsides:** browsers can't call gRPC directly (need gRPC-Web + a proxy); binary payloads are hard to inspect with curl; HTTP caching/CDNs don't apply.
- **Typical split:** REST/GraphQL for public and browser clients; gRPC between internal services.

### GraphQL

#### The problem it solves

The mobile app's "order details" screen needs: the order, the restaurant's name, and each item's name. With REST:

```text
GET /v1/orders/42                 → order (items have only menu_item_id)
GET /v1/restaurants/7             → full restaurant object (40 fields; we need 1)  ← over-fetching
GET /v1/menu-items/301            → item name                                    ← one call per item
GET /v1/menu-items/305            →  …                                           ← under-fetching
```
4+ round trips on a slow mobile network, mostly downloading data the screen ignores.

With GraphQL the client sends **one query describing exactly the shape it wants**:

```graphql
query {
  order(id: 42) {
    status
    restaurant { name }
    items { qty  menuItem { name price } }
  }
}
```
and gets back exactly that shape:

```json
{"data": {"order": {"status": "PLACED",
  "restaurant": {"name": "Udupi Café"},
  "items": [{"qty": 2, "menuItem": {"name": "Masala Dosa", "price": 12000}}]}}}
```

#### How the server executes a query: resolvers

The server has a **schema** (types and fields) and a **resolver function per field** that knows how to fetch that field:

```text
Query.order(id)        → SELECT * FROM orders WHERE id = 42
Order.restaurant       → SELECT * FROM restaurants WHERE id = order.restaurant_id
Order.items            → SELECT * FROM order_items WHERE order_id = 42
OrderItem.menuItem     → SELECT * FROM menu_items WHERE id = item.menu_item_id
```
The engine walks the query tree and calls the resolver for each field it reaches. This is what makes GraphQL flexible — and also what causes its most famous problem.

#### The N+1 query problem — what actually happens

Query: "10 latest posts, each with its author's name":

```graphql
query { posts(limit: 10) { title author { name } } }
```

The engine runs `Query.posts` once, then runs the `Post.author` resolver **once per post**:

```text
SELECT * FROM posts ORDER BY created_at DESC LIMIT 10      ← 1 query
SELECT * FROM users WHERE id = 3                           ← post 1's author
SELECT * FROM users WHERE id = 8                           ← post 2's author
SELECT * FROM users WHERE id = 3                           ← post 3's author (same user again!)
... 10 author queries in total
```
**1 query for the list + N queries for the related items = N+1.** With 100 posts that's 101 round trips to the database, and the same user is fetched repeatedly. Each resolver is written independently and has no idea the others exist.

#### DataLoader: the fix — batching + per-request caching

Idea: instead of each `author` resolver querying immediately, it **asks a loader for user 3** and waits. The loader:
1. **Collects** every key requested during the current step of execution (all 10 author IDs).
2. **Removes duplicates** (user 3 asked twice → once).
3. Runs **one batched query**: `SELECT * FROM users WHERE id IN (3, 8, 5, …)`.
4. Hands each waiting resolver its own user.

```text
Without DataLoader:  1 + 10 queries      With DataLoader:  1 + 1 query
```
A new loader is created **per request**, so its cache never leaks data between users or serves stale data across requests.

Runnable simulation (asyncio; the "database" just records the SQL it receives):

```python
import asyncio

POSTS = [{"id": i, "title": f"post {i}", "author_id": a} for i, a in enumerate([3, 8, 3, 5, 8], 1)]
USERS = {3: "asha", 5: "ravi", 8: "meera"}

class FakeDB:
    def __init__(self):
        self.queries: list[str] = []

    async def posts(self, limit):
        self.queries.append(f"SELECT * FROM posts LIMIT {limit}")
        return POSTS[:limit]

    async def user(self, uid):
        self.queries.append(f"SELECT * FROM users WHERE id = {uid}")
        return {"id": uid, "name": USERS[uid]}

    async def users(self, ids):
        self.queries.append(f"SELECT * FROM users WHERE id IN ({', '.join(map(str, ids))})")
        return {uid: {"id": uid, "name": USERS[uid]} for uid in ids}

class DataLoader:
    """Collects keys requested in the same event-loop tick, then loads them in one batch."""
    def __init__(self, batch_fn):
        self.batch_fn = batch_fn
        self.cache: dict = {}              # key -> Future (dedupes repeated keys)
        self.pending: dict = {}
        self.scheduled = False

    def load(self, key):
        if key in self.cache:
            return self.cache[key]
        fut = asyncio.get_running_loop().create_future()
        self.cache[key] = self.pending[key] = fut
        # dispatch after all currently-running resolvers have asked
        if not self.scheduled:
            self.scheduled = True
            asyncio.get_running_loop().call_soon(lambda: asyncio.ensure_future(self._dispatch()))
        return fut

    async def _dispatch(self):
        batch, self.pending, self.scheduled = self.pending, {}, False
        results = await self.batch_fn(sorted(batch))
        for key, fut in batch.items():
            fut.set_result(results[key])

async def resolve_naive(db):
    posts = await db.posts(5)
    async def author(p):                   # the Post.author resolver, run once per post
        return await db.user(p["author_id"])
    authors = await asyncio.gather(*(author(p) for p in posts))
    return [(p["title"], a["name"]) for p, a in zip(posts, authors)]

async def resolve_with_loader(db):
    loader = DataLoader(db.users)          # one loader per request
    posts = await db.posts(5)
    async def author(p):
        return await loader.load(p["author_id"])
    authors = await asyncio.gather(*(author(p) for p in posts))
    return [(p["title"], a["name"]) for p, a in zip(posts, authors)]

db1, db2 = FakeDB(), FakeDB()
r1 = asyncio.run(resolve_naive(db1))
r2 = asyncio.run(resolve_with_loader(db2))
assert r1 == r2 == [("post 1", "asha"), ("post 2", "meera"), ("post 3", "asha"), ("post 4", "ravi"), ("post 5", "meera")]
assert len(db1.queries) == 6                                   # 1 + 5  (N+1)
assert db2.queries == ["SELECT * FROM posts LIMIT 5",
                       # 1 + 1, duplicates removed
                       "SELECT * FROM users WHERE id IN (3, 5, 8)"]
```

The same N+1 problem appears in REST code too (an ORM loop that lazily loads each item's relation). The fixes are the same idea: batch with `IN (...)`, or join.

#### Why HTTP caching is harder with GraphQL

- REST: each resource has its own URL (`GET /restaurants/7`) → CDNs and browsers cache by URL, ETags per resource.
- GraphQL: usually every request is `POST /graphql` with a different query body → HTTP caches don't cache POSTs, and two queries for the same restaurant asking for different fields produce different responses.
- Fixes:
  - **Persisted queries:** the client sends a hash of a pre-registered query via GET (`/graphql?id=abc123&variables=…`) → cacheable URL again, and only known queries are allowed.
  - **Client-side normalized cache** (Apollo, Relay): stores objects by `type + id` and reuses them across queries.
  - **Server-side data caching** inside resolvers/loaders (Redis), since response-level caching doesn't fit.

#### Expensive queries (and how to stop them)

Clients can write any query, including very expensive ones:

```graphql
query { user(id: 1) { friends(first: 100) { friends(first: 100) { friends(first: 100) { name } } } } }
```
That's up to 100 × 100 × 100 = **1,000,000 user lookups** from one small request. Protections:
- **Depth limit** (reject queries nested deeper than, say, 7 levels).
- **Complexity/cost scoring:** each field has a cost; list fields multiply by their page size; reject queries over a budget.
- **Mandatory pagination** on list fields (`first ≤ 100`).
- **Timeouts** and per-client rate limits by cost, not by request count.
- **Persisted queries only** for public clients (an allowlist).

#### Field-level authorization

A user's `email` should be visible only to that user and admins. In REST you'd write a separate endpoint; in GraphQL the same `User` type is reachable from many paths (post author, friend list, comment author) → the check must live **in the field's resolver** (or a shared policy layer), not in one endpoint:

```text
User.email resolver:
    if viewer.id == user.id or viewer.is_admin: return user.email
    else: return null (or an error)
```

#### Writes and live updates

- **Mutations** for writes: `mutation { placeOrder(input: {...}) { id status } }` — returns the fields the client wants back.
- **Subscriptions** for live updates (usually over WebSocket): `subscription { orderStatus(id: 42) { status } }`.

#### REST vs GraphQL vs gRPC

| | REST | GraphQL | gRPC |
|---|---|---|---|
| Best for | Public APIs, simple CRUD, cacheable reads | Many client screens needing different data shapes (mobile/web) | Internal service-to-service, low latency, streaming |
| Payload | JSON | JSON (shape chosen by client) | Binary protobuf |
| HTTP caching / CDN | Excellent | Hard (persisted queries help) | No |
| Main risks | Over/under-fetching, many round trips | N+1, expensive queries, field-level auth | Browser support, debugging |

### Real-time communication

The question is: **how does the server tell the client that something changed** (new message, order status, LLM tokens)?

```text
Short polling:   C: any news? → S: no   … 5 s …  C: any news? → S: no  … 5 s … C: any news? → S: yes!
                 Simple, but mostly wasted requests, and updates arrive up to 5 s late.

Long polling:    C: any news? → S holds the request open … 20 s … (event!) → S: yes, here it is
                 C immediately asks again. Near-instant updates over plain HTTP; one held request per client.

SSE:             C: GET /events (Accept: text/event-stream)
                 S keeps the response open and writes:
                     id: 101
                     data: {"order": 42, "status": "PREPARING"}

                     id: 102
                     data: {"order": 42, "status": "PICKED_UP"}
                 If the connection drops, the browser reconnects automatically and sends
                 Last-Event-ID: 102 → server resumes from there. Server → client only.

WebSocket:       C: GET /chat  Upgrade: websocket  Connection: Upgrade  Sec-WebSocket-Key: …
                 S: 101 Switching Protocols
                 Now one TCP connection carries small frames in BOTH directions, anytime.

Webhooks:        Server-to-server. You give a provider your URL; when an event happens
                 (payment succeeded), the provider POSTs it to you.
```

| Option | Direction | Pros | Cons | Use |
|---|---|---|---|---|
| Short polling | Client pulls | Trivial | Wasteful, delayed | Rare updates, admin dashboards |
| Long polling | Client pulls, server holds | Works everywhere | Reconnect per message, held connections | Fallback when nothing else works |
| **SSE** | Server → client | Plain HTTP, auto-reconnect + resume, simple | One direction, text only | LLM token streaming, notifications, live scores, order tracking |
| **WebSocket** | Both ways | Low overhead per message, bidirectional | Stateful connections, harder to load balance | Chat, multiplayer games, collaborative editing |
| Webhooks | Server → your server | No polling between companies | You must verify, dedupe, and handle retries | Payments, GitHub, Shopify events |

**Scaling WebSockets (or SSE):** a connection lives on one specific server, so a message for user U must reach *that* server.

```text
User U ══ WebSocket ══► Gateway-3
                           ▲
Redis: conn:U → gateway-3  │ (registry, refreshed by heartbeats)
                           │
Chat service: "send to U" → look up gateway-3 → publish to channel gateway-3 → Gateway-3 writes to U's socket
```
Also: least-connections load balancing; drain servers gradually during deploys; clients reconnect with **jittered** backoff so 1M clients don't reconnect in the same second.

**Receiving webhooks safely:** verify a signature (so attackers can't fake "payment succeeded"), reject old timestamps (so a captured request can't be replayed), process idempotently by event ID (providers retry), and respond 2xx quickly (queue the real work).

```python
import hashlib
import hmac

SECRET = b"whsec_demo_secret"

def sign(body: bytes, timestamp: int) -> str:                 # what the provider does
    return hmac.new(SECRET, f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()

seen_event_ids: set[str] = set()

def handle_webhook(body: bytes, timestamp: int, signature: str, now: int, event_id: str) -> int:
    if abs(now - timestamp) > 300:
        return 400                                            # too old: possible replay
    if not hmac.compare_digest(sign(body, timestamp), signature):
        return 401                                            # not from the provider
    if event_id in seen_event_ids:
        # duplicate delivery: ack, do nothing
        return 200
    seen_event_ids.add(event_id)
    # enqueue real processing here
    return 200

body = b'{"type": "payment.succeeded", "order_id": 42}'
sig = sign(body, 1_000)
assert handle_webhook(body, 1_000, sig, now=1_010, event_id="evt_1") == 200
# retry, ignored
assert handle_webhook(body, 1_000, sig, now=1_020, event_id="evt_1") == 200
assert handle_webhook(b'{"type": "payment.succeeded", "order_id": 99}', 1_000, sig, 1_010, "evt_2") == 401
assert handle_webhook(body, 1_000, sig, now=5_000, event_id="evt_3") == 400
```

### Voice and video: WebRTC in five minutes

*Asked occasionally, usually as a follow-up to chat ("now add voice and video calls").*

Audio and video can't tolerate TCP's retransmission delays, and routing every call through your servers is expensive, so browsers and apps use **WebRTC**:

```text
1. Signaling (your server, e.g. over WebSocket): the two clients exchange
   "offers/answers" describing codecs and their network addresses (ICE candidates).
2. NAT traversal: each client asks a STUN server "what's my public IP:port?"
   and tries to connect directly (peer-to-peer, over UDP).
3. If a direct path is impossible (strict corporate NAT/firewalls), traffic is
   relayed through a TURN server — always works, but costs you bandwidth.
4. Media flows encrypted (SRTP); the codec adapts bitrate to the network.
```

- **Mesh** (everyone sends to everyone) works for 2–4 people; upload bandwidth explodes after that.
- **SFU** (selective forwarding unit): each participant uploads one stream to a server, which forwards it to the others — the standard for group calls. With **simulcast**, clients upload several qualities and the SFU picks one per receiver.
- **MCU** mixes everything into one stream server-side — least client work, most server CPU; rarely used now.

A full design is in [Problem: Video calling (Zoom / Google Meet)](hld-problems.md#problem-video-calling-zoom--google-meet).

### Pagination

You never return 1 million orders in one response. Two common ways to page:

**Offset pagination:** `GET /orders?limit=20&offset=40` → `SELECT … ORDER BY created_at DESC LIMIT 20 OFFSET 40`.

Two problems:
1. **Slow for deep pages:** for `OFFSET 100000` the database still walks past 100,000 rows and throws them away.
2. **Duplicates/skips when data changes:** you load page 1 (posts 10, 9, 8). Someone creates post 11. Page 2 is now "skip 3" → skips 11, 10, 9 → returns 8, 7, 6 → **post 8 appears twice**.

**Cursor (keyset) pagination:** "give me 20 items *after this one*":

```sql
-- page 1
SELECT id, created_at FROM posts ORDER BY created_at DESC, id DESC LIMIT 3;
-- last row was (created_at=80, id=8) → cursor
-- page 2
SELECT id, created_at FROM posts
WHERE (created_at, id) < (80, 8)            -- strictly after the last row we showed
ORDER BY created_at DESC, id DESC LIMIT 3;
```
- Uses the index on `(created_at, id)` to **jump** straight to the right spot → same speed for page 1 and page 10,000.
- New rows at the top don't shift later pages → no duplicates.
- `id` is the **tie-breaker**: two posts with the same `created_at` still have a strict order.
- The cursor goes to the client as an **opaque token** (base64 of `{"created_at": 80, "id": 8}`) so clients don't build it themselves and you can change it later.
- Trade-off: no "jump to page 57" — fine for feeds and infinite scroll, which is most APIs.

```python
import base64
import json
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE posts (id INTEGER PRIMARY KEY, created_at INTEGER)")
db.execute("CREATE INDEX idx_posts_feed ON posts (created_at DESC, id DESC)")
db.executemany("INSERT INTO posts VALUES (?, ?)", [(i, i * 10) for i in range(1, 11)])

def offset_page(limit, offset):
    return [r[0] for r in db.execute(
        "SELECT id FROM posts ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?", (limit, offset))]

def cursor_page(limit, cursor=None):
    if cursor is None:
        rows = db.execute("SELECT id, created_at FROM posts ORDER BY created_at DESC, id DESC LIMIT ?", (limit,))
    else:
        c = json.loads(base64.urlsafe_b64decode(cursor))
        rows = db.execute("SELECT id, created_at FROM posts WHERE (created_at, id) < (?, ?) "
                          "ORDER BY created_at DESC, id DESC LIMIT ?", (c["created_at"], c["id"], limit))
    rows = rows.fetchall()
    next_cursor = base64.urlsafe_b64encode(json.dumps(
        {"created_at": rows[-1][1], "id": rows[-1][0]}).encode()).decode() if rows else None
    return [r[0] for r in rows], next_cursor

page1 = offset_page(3, 0)
c_page1, cursor = cursor_page(3)
# a new post arrives between page loads
db.execute("INSERT INTO posts VALUES (11, 110)")
page2 = offset_page(3, 3)
c_page2, _ = cursor_page(3, cursor)
assert page1 == [10, 9, 8] and page2 == [8, 7, 6]          # offset: post 8 shown twice
# cursor: correct continuation
assert c_page1 == [10, 9, 8] and c_page2 == [7, 6, 5]
```

### Idempotency

**The problem, concretely:**

```text
App ── POST /payments {amount: 500} ──► Server: charges the card ✔ … response lost (network drop / timeout)
App sees a timeout. Did it work? It retries:
App ── POST /payments {amount: 500} ──► Server: charges the card AGAIN ✘   → customer charged ₹1,000
```
Timeouts are normal on mobile networks, load balancers retry, users double-tap. Any POST that creates or charges something needs protection.

**The fix: an idempotency key**

1. The client generates a unique ID **per logical action** (one per "Pay" tap, not per HTTP attempt) and sends it as `Idempotency-Key: 6f1c…`. Retries reuse the same key.
2. The server records the key **atomically before doing the work** (unique constraint), does the work, then stores the response under that key.
3. A retry with the same key gets the **stored response** — the card is not charged again.

```text
idempotency_keys
  key (PRIMARY KEY) | request_hash | status (IN_PROGRESS / DONE) | response | created_at
```

Edge cases interviewers ask about:
- **Two retries arrive at the same time:** the unique constraint lets only one insert win; the other sees `IN_PROGRESS` → returns 409 ("still processing, retry later").
- **Same key, different body** (client bug): compare a hash of the request → 422.
- **Server crashes mid-way:** the row is stuck IN_PROGRESS → expire it after a timeout, or make the work itself safe to resume (e.g., pass the same key to the payment provider, which also dedupes).
- Keys expire (e.g., after 24 h) to bound storage.
- The same idea protects **consumers** of queues (dedupe by message ID) and **webhook handlers** (dedupe by event ID).

```python
import hashlib
import json
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE idempotency_keys (key TEXT PRIMARY KEY, request_hash TEXT, status TEXT, response TEXT)")
charges = []

def create_payment(key: str, body: dict) -> tuple[int, dict]:
    req_hash = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    try:
        db.execute("INSERT INTO idempotency_keys VALUES (?, ?, 'IN_PROGRESS', NULL)", (key, req_hash))
        db.commit()
    except sqlite3.IntegrityError:                               # key seen before
        stored_hash, status, response = db.execute(
            "SELECT request_hash, status, response FROM idempotency_keys WHERE key = ?", (key,)).fetchone()
        if stored_hash != req_hash:
            return 422, {"error": "idempotency key reused with a different request"}
        if status == "IN_PROGRESS":
            return 409, {"error": "request still in progress"}
        # replay the original result
        return 200, json.loads(response)
    # the side effect, done once
    charges.append(body["amount"])
    response = {"payment_id": len(charges), "amount": body["amount"], "status": "SUCCEEDED"}
    db.execute("UPDATE idempotency_keys SET status = 'DONE', response = ? WHERE key = ?",
               (json.dumps(response), key))
    db.commit()
    return 201, response

assert create_payment("k1", {"amount": 500})[0] == 201
# client retry after a timeout
status, resp = create_payment("k1", {"amount": 500})
assert status == 200 and resp["payment_id"] == 1 and charges == [500]   # charged once
# same key, different request
assert create_payment("k1", {"amount": 900})[0] == 422
```

### Other API concerns

- **Authentication:** API keys for server-to-server partners; OAuth2 access tokens (often JWTs) for user-facing apps (details in [Security](reliability-security-ops.md#security)).
- **Rate limiting** per API key/user, returning 429 + `Retry-After` (algorithms in [Rate limiting](reliability-security-ops.md#rate-limiting)).
- **Validation at the edge:** reject oversized bodies, wrong types and missing fields before they reach business logic (schema validation from an OpenAPI spec).
- **Documentation and contracts:** OpenAPI (REST), `.proto` (gRPC), the schema (GraphQL) → generate clients and mock servers from them.
- **BFF (Backend for Frontend):** a thin API layer per client type that calls several internal services and returns exactly what that screen needs:

```text
Mobile app ─► Mobile BFF ─┬─► Order service
                          ├─► Restaurant service      one call from the phone,
                          └─► Delivery service        fan-out happens inside the data center
Web app    ─► Web BFF ────┘  (different shape, same services)
```
  Same benefit as GraphQL (fewer mobile round trips), but with server-defined responses per screen.
- **Long-running operations:** return `202 Accepted` + a status URL (`/v1/exports/77`); the client polls it, or gets a webhook/SSE event when done.

### API design in practice: versioning and shapes

- **Stripe's date-based versions.** Instead of `/v1` → `/v2`, Stripe pins each account to the API version that was current when it integrated (identified by a date), and lets requests override it with a header. Internally, they keep the latest behaviour and apply "version change" transformations backwards for older clients — so they can keep shipping without breaking anyone. It's a heavier system than path versioning, worth it when thousands of businesses depend on your API and can't all upgrade at once.
- **GitHub's GraphQL API (2016).** GitHub launched a GraphQL API alongside REST largely because integrators needed many REST calls to assemble one view (repositories, then issues, then labels…). GraphQL let them ask for exactly that shape in one request — the over/under-fetching problem from [GraphQL](#graphql) in a real product.
- **gRPC (open-sourced by Google in 2015)** came from Stubby, the RPC system Google had used internally for years between its services. That lineage explains its priorities: strong contracts, efficient binary encoding, deadlines and streaming — service-to-service concerns, not browser ones.
