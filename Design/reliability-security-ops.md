# Reliability, security, observability and architecture

Resilience patterns, security, observability, and architecture and deployment styles.

## Contents

- [Reliability and resilience](#reliability-and-resilience)
  - [Availability math](#availability-math)
  - [Timeouts](#timeouts)
  - [Retries](#retries)
  - [Circuit breaker](#circuit-breaker)
  - [Bulkheads, load shedding, graceful degradation](#bulkheads-load-shedding-graceful-degradation)
  - [Rate limiting](#rate-limiting)
  - [Redundancy, failover, disaster recovery](#redundancy-failover-disaster-recovery)
  - [Idempotency everywhere](#idempotency-everywhere)
  - [Practices that came out of production pain](#practices-that-came-out-of-production-pain)
- [Security](#security)
  - [Authentication: who are you?](#authentication-who-are-you)
  - [OAuth 2.0 and OpenID Connect](#oauth-20-and-openid-connect)
  - [Authorization: what are you allowed to do?](#authorization-what-are-you-allowed-to-do)
  - [Protecting data](#protecting-data)
  - [Common attacks and their fixes](#common-attacks-and-their-fixes)
  - [Breaches worth learning from](#breaches-worth-learning-from)
- [Observability](#observability)
  - [Metrics — numbers over time](#metrics--numbers-over-time)
  - [Logs — what happened, in detail](#logs--what-happened-in-detail)
  - [Traces — one request's journey across services](#traces--one-requests-journey-across-services)
  - [SLIs, SLOs, SLAs and error budgets](#slis-slos-slas-and-error-budgets)
  - [Alerting that people don't ignore](#alerting-that-people-dont-ignore)
  - [Where these ideas came from](#where-these-ideas-came-from)
- [Architecture styles and deployment](#architecture-styles-and-deployment)
  - [Monolith vs microservices](#monolith-vs-microservices)
  - [Other styles](#other-styles)
  - [Containers and Kubernetes (enough for HLD)](#containers-and-kubernetes-enough-for-hld)
  - [Deployment strategies](#deployment-strategies)
  - [Stories behind the trade-offs](#stories-behind-the-trade-offs)

---

## Reliability and resilience

### Availability math

Availability = fraction of time the system works. "Nines" translate into allowed downtime:

| Availability | Downtime per year | Per month | Per day |
|---|---|---|---|
| 99% ("two nines") | 3.65 days | 7.2 h | 14.4 min |
| 99.9% | 8.8 h | 43 min | 1.4 min |
| 99.99% | 53 min | 4.3 min | 8.6 s |
| 99.999% | 5.3 min | 26 s | 0.9 s |

**Dependencies in series multiply** — every component a request *needs* lowers availability:

```text
LB (99.99%) → App (99.9%) → DB (99.95%)   →   0.9999 × 0.999 × 0.9995 ≈ 99.84%
```
A service calling 10 dependencies at 99.9% each is at best ~99.0%.

**Redundancy in parallel adds nines** — the system works if *any* copy works:

```text
one replica at 99%             → 99%
two independent replicas       → 1 − (0.01 × 0.01) = 99.99%
three                          → 99.9999%
```
(Only if failures are independent — two replicas on the same rack, same deploy, or same bug fail together.)

```python
def series(*a): 
    p = 1.0
    for x in a:
        p *= x
    return p

def parallel(a, n):
    return 1 - (1 - a) ** n

def downtime_minutes_per_year(a):
    return (1 - a) * 365 * 24 * 60

assert round(series(0.9999, 0.999, 0.9995), 4) == 0.9984
assert round(parallel(0.99, 2), 4) == 0.9999
assert round(downtime_minutes_per_year(0.999)) == 526        # ≈ 8.8 hours
# 10 dependencies at three nines each
assert series(*[0.999] * 10) < 0.991
```

**Takeaways for design:** fewer hard dependencies on the request path; make optional ones optional (degrade instead of fail); replicate across independent failure domains (availability zones).

### Timeouts

Without a timeout, one slow dependency takes everything down:

```text
Payment API normally answers in 100 ms; today it hangs forever.
Your service has 200 worker threads. Each request to it waits… and waits.
After a few seconds all 200 threads are stuck waiting → your service stops answering EVERYTHING,
including requests that never touch payments. Your callers' threads pile up next → cascading failure.
```

- **Every network call needs a timeout** (connect timeout + read timeout).
- **Size it from the dependency's latency:** a little above its p99 (p99 = 300 ms → timeout ~500 ms–1 s), not 30 s.
- **Deadline propagation:** the edge gives the whole request a budget (e.g., 2 s). Each hop passes on the *remaining* budget; a service doesn't start work it can't finish in time.

```text
Gateway: deadline = now + 2000 ms
  → Order service (used 300 ms) calls Inventory with 1700 ms remaining
     → Inventory calls DB with 1650 ms remaining … if the remaining budget is < expected cost, fail fast
```

### Retries

Many failures are transient (a pod restarting, a dropped connection, a 503 during a deploy). A retry often succeeds. But naive retries make outages worse.

**Rules:**
1. Retry only **transient** errors: timeouts, connection errors, 429, 502/503/504. Never retry 400/401/403/404/422 — they'll fail again.
2. Retry only **idempotent** operations — or make them idempotent with an idempotency key ([Idempotency](api-design.md#idempotency)).
3. **Exponential backoff:** wait 100 ms, 200 ms, 400 ms, 800 ms… (gives the dependency time to recover).
4. **Jitter:** randomize the wait. Without jitter, 10,000 clients that failed at the same moment all retry at exactly 100 ms, then 200 ms — synchronized waves that knock the service down again.
5. **Cap attempts** (e.g., 3) and total time (stay within the deadline).
6. **Retry at one layer only.** If the app, the service mesh, and the client SDK each retry 3×, one user request becomes 3 × 3 × 3 = 27 calls to a struggling service.
7. **Retry budget:** retries limited to e.g. 10% of normal traffic, so during a real outage retries can't multiply load.

```python
import random

def backoff_delays(attempts: int, base=0.1, cap=5.0, rng=random.Random(0)) -> list[float]:
    """'Full jitter': sleep a random time between 0 and the exponential ceiling."""
    return [rng.uniform(0, min(cap, base * 2 ** i)) for i in range(attempts)]

RETRYABLE = {429, 502, 503, 504}

def call_with_retries(call, max_attempts=4, sleep=lambda s: None):
    for attempt, delay in enumerate(backoff_delays(max_attempts - 1) + [None], start=1):
        status = call()
        if status < 400:
            return status, attempt
        if status not in RETRYABLE or delay is None:
            # permanent error, or out of attempts
            return status, attempt
        sleep(delay)

responses = iter([503, 503, 200])
# transient → succeeded on 3rd try
assert call_with_retries(lambda: next(responses)) == (200, 3)
# not retryable → stop immediately
assert call_with_retries(lambda: 404) == (404, 1)
always_down = call_with_retries(lambda: 503)
# gave up after max attempts
assert always_down == (503, 4)

delays = backoff_delays(5)
assert all(0 <= d <= min(5.0, 0.1 * 2 ** i) for i, d in enumerate(delays))
```

### Circuit breaker

Retries help with blips. During a **real outage**, you want the opposite: stop calling the broken dependency, fail fast, give it room to recover.

```text
        failures exceed threshold
CLOSED ───────────────────────────► OPEN ──(cool-down, e.g. 30 s)──► HALF-OPEN
(calls pass,                    (calls fail immediately,           (let a few trial calls through)
 failures counted)               use a fallback)                      │ success → CLOSED
   ▲                                                                   │ failure → OPEN again
   └───────────────────────────────────────────────────────────────────┘
```

Why it helps:
- Your threads aren't stuck waiting on timeouts → your service stays responsive.
- The failing dependency isn't hammered while it's trying to recover.
- You can serve a **fallback**: cached data, a default ("recommendations unavailable"), or a queued "we'll process this shortly".

```python
class CircuitOpen(Exception): ...

class CircuitBreaker:
    def __init__(self, failure_threshold=3, cooldown=30.0, clock=None):
        self.threshold, self.cooldown, self.clock = failure_threshold, cooldown, clock
        self.state, self.failures, self.opened_at = "CLOSED", 0, 0.0

    def call(self, fn):
        if self.state == "OPEN":
            if self.clock() - self.opened_at < self.cooldown:
                raise CircuitOpen("failing fast")            # don't even try
            # cool-down over: allow a trial call
            self.state = "HALF_OPEN"
        try:
            result = fn()
        except Exception:
            self.failures += 1
            if self.state == "HALF_OPEN" or self.failures >= self.threshold:
                self.state, self.opened_at = "OPEN", self.clock()
            raise
        self.state, self.failures = "CLOSED", 0
        return result

now = [0.0]
cb = CircuitBreaker(failure_threshold=3, cooldown=30, clock=lambda: now[0])
calls = []
def broken():
    calls.append(now[0])
    raise TimeoutError("payment service timeout")

for _ in range(3):
    try:
        cb.call(broken)
    except TimeoutError:
        pass
assert cb.state == "OPEN" and len(calls) == 3
# 100 more requests during the outage
for _ in range(100):
    try:
        cb.call(broken)
    except CircuitOpen:
        pass
# none reached the broken service
assert len(calls) == 3
now[0] = 31
# trial call succeeded → closed again
assert cb.call(lambda: "ok") == "ok" and cb.state == "CLOSED"
```

### Bulkheads, load shedding, graceful degradation

**Bulkheads** (named after ship compartments that stop one leak from sinking the ship): give each dependency its **own** limited pool of threads/connections.

```text
Without bulkheads: one shared pool of 200 threads
  recommendations service hangs → all 200 threads stuck on it → checkout also dead

With bulkheads:
  checkout calls      → pool of 120
  search calls        → pool of 50
  recommendations     → pool of 30   ← hangs: only these 30 are stuck; checkout unaffected
```
In code this is often just a semaphore per dependency: try to acquire; if none free, fail fast or use the fallback.

**Load shedding:** when overloaded, reject some requests **early and cheaply** (429/503) so the ones you accept stay fast. Serving everyone slowly usually means timing out for everyone.
- Prioritize: checkout and login before recommendations and analytics.
- Shed based on queue length, in-flight requests, or CPU, before latency explodes.

**Graceful degradation:** lose features, not the whole page.

```text
Product page dependencies:   product info (required) · price (required)
                             reviews · recommendations · "people also bought" (optional)
Reviews service down        → show the page without reviews ("reviews temporarily unavailable")
Recommendations down        → show popular items from a static cache
Price service down          → can't sell safely → show "temporarily unavailable" for the buy button
```

**Queue-based load leveling:** put a queue in front of a slow backend so bursts are absorbed and processed at a steady rate (with backpressure, [Backpressure](distributed-systems.md#backpressure)).

```python
import threading

class Bulkhead:
    def __init__(self, max_concurrent: int):
        self.slots = threading.BoundedSemaphore(max_concurrent)

    def call(self, fn, fallback):
        # pool exhausted → don't queue, degrade
        if not self.slots.acquire(blocking=False):
            return fallback()
        try:
            return fn()
        finally:
            self.slots.release()

recommendations = Bulkhead(max_concurrent=2)
release = threading.Event()
# 2 slow calls + the test itself
both_slots_busy = threading.Barrier(3)

def slow_recs():
    # signal "I'm holding a slot"
    both_slots_busy.wait()
    # recommendation service is hanging
    release.wait(5)
    return ["item1", "item2"]

slow_results = []
slow = [threading.Thread(target=lambda: slow_results.append(
    recommendations.call(slow_recs, fallback=lambda: ["popular-item"]))) for _ in range(2)]
for t in slow: t.start()
# now both slots are definitely taken
both_slots_busy.wait()
extra = [recommendations.call(slow_recs, fallback=lambda: ["popular-item"]) for _ in range(3)]
# degraded instantly instead of piling up
assert extra == [["popular-item"]] * 3
release.set()
for t in slow: t.join()
assert slow_results == [["item1", "item2"]] * 2
```

### Rate limiting

**Why:** protect your service from abuse and overload, enforce fair use between customers, enforce pricing tiers ("free plan: 100 requests/min"), and protect paid downstream APIs.

**Where:** at the API gateway (per API key/user/IP), inside services (protect themselves), and in client SDKs (be polite to others).

**Algorithms, with what they actually do:**

**Fixed window counter** — count requests per calendar minute.
```text
limit 100/min:  12:00:00–12:00:59 → counter; reset at 12:01:00
problem: 100 requests at 12:00:59 + 100 at 12:01:00
         = 200 requests in 2 seconds
```

**Sliding window log** — store a timestamp per request; allow if fewer than 100 timestamps in the last 60 s. Exact, but stores every request (memory heavy at scale).

**Sliding window counter** — approximate the sliding window with two fixed windows:
```text
now = 12:01:15 (25% into the current minute)
estimate = current_minute_count + previous_minute_count × (1 − 0.25)
         = 30 + 80 × 0.75 = 90 → allowed (< 100)
```
Two counters per client, smooths the boundary burst. A good default.

**Token bucket** — a bucket holds up to C tokens and refills at R tokens/second; each request takes one token.
```text
C = 10, R = 1/s:  an idle client can burst 10 requests instantly,
                  then sustain 1 per second
```
Allows short bursts (good for real users) while capping the average. Used by AWS, Stripe, most API gateways.

**Leaky bucket** — requests enter a queue that drains at a fixed rate → perfectly smooth output; bursts wait or are dropped. Good for shaping traffic to a fragile downstream.

| Algorithm | Memory per client | Bursts | Accuracy |
|---|---|---|---|
| Fixed window | 1 counter | Up to 2× at window edges | Approximate |
| Sliding window log | 1 timestamp per request | No | Exact |
| Sliding window counter | 2 counters | Smoothed | Close to exact |
| Token bucket | 2 numbers | Yes, up to capacity | Exact for its definition |
| Leaky bucket | A queue | Queued, output smooth | Exact for its definition |

Runnable implementations of all of these, with a pluggable strategy per client, are in [the LLD rate limiter chapter](lld-problems.md#problem-rate-limiter).

**Distributed rate limiting:** with 50 gateway instances, the count must be shared → keep counters in Redis and update them **atomically** with a Lua script (otherwise two gateways both read "99" and both allow). Full design in [Problem: Rate limiter (distributed)](hld-problems.md#problem-rate-limiter-distributed).

**Responding:** `429 Too Many Requests` with `Retry-After: 30` and headers like `X-RateLimit-Limit: 100`, `X-RateLimit-Remaining: 0`, `X-RateLimit-Reset: 1735689600` so clients can back off properly.

### Redundancy, failover, disaster recovery

**Find single points of failure:** for every box in your diagram ask "what happens if this dies right now?"

| Component | Make it redundant by |
|---|---|
| Stateless app servers | ≥ 2 instances per availability zone behind a load balancer |
| Load balancer | Managed multi-AZ LB, or active-passive pair with a floating IP |
| Database | Primary + synchronous standby in another AZ, automatic failover; replicas for reads |
| Cache | Replicated Redis (primary + replica, Sentinel/Cluster) — and the app survives a cold cache |
| Queue | Replicated brokers (Kafka RF=3) |
| Object storage | Already replicated by the provider |
| Region | Multi-region only if the business needs it (see below) |

**Availability zones (AZs):** separate data centers in one region with independent power/network, ~1–2 ms apart. Spreading across 2–3 AZs is the standard baseline — synchronous replication between them is affordable.

**RPO and RTO — the two numbers that define disaster recovery:**
- **RPO (recovery point objective):** how much data you can afford to lose. "RPO = 5 min" → backups/replication must be at most 5 minutes behind.
- **RTO (recovery time objective):** how long you can be down. "RTO = 1 h" → you must be able to restore and switch over within an hour.

| Strategy | RPO | RTO | Cost |
|---|---|---|---|
| Backups copied to another region | Hours | Hours | $ |
| Pilot light (DB replicated, servers off) | Seconds–minutes | ~30 min | $$ |
| Warm standby (scaled-down copy running) | Seconds | Minutes | $$$ |
| Active-active (both regions serve) | ~0 (or conflicts to resolve) | ~0 | $$$$ |

**Backups:** regular snapshots + continuous WAL archiving (point-in-time recovery). A backup you've never **restored** is a hope, not a backup — test restores regularly.

**Multi-region:**
- **Active-passive:** one region serves traffic; the other is a standby. Simpler; failover takes minutes.
- **Active-active:** both serve users (lower latency worldwide, survives a region loss) but you must handle concurrent writes in two regions — partition data by region (each user has a home region) or use conflict resolution/globally consistent databases.
- Route users with GeoDNS / anycast, and health-check regions.

### Idempotency everywhere

Retries happen at every level, often without you asking:

```text
User double-taps "Pay" · mobile client retries on timeout · load balancer retries a failed upstream ·
service mesh retries · queue redelivers a message after a consumer crash · a cron job re-runs after a deploy
```
So **every write path must be safe to repeat**:
- Client-supplied **idempotency keys** for APIs that create/charge things ([Idempotency](api-design.md#idempotency)).
- **Unique constraints** (one booking per seat per show, one row per event ID).
- **Upserts** instead of blind inserts.
- **Conditional updates / version checks** (`UPDATE … WHERE status = 'PENDING'`).
- **Dedup tables** for consumers (processed message IDs).
- Natural idempotency: "set status = SHIPPED" is safe to repeat; "add 1 to count" is not.

### Practices that came out of production pain

- **Chaos engineering (Netflix, 2011):** after moving to AWS, Netflix built **Chaos Monkey** to randomly terminate production instances during working hours, forcing every service to tolerate instance loss. It grew into the "Simian Army" (latency injection, zone outages) and the discipline of chaos engineering: if failure is inevitable, rehearse it on purpose.
- **Circuit breakers as a library (Netflix Hystrix, 2012):** Hystrix popularized circuit breakers, bulkheads (thread pool per dependency) and fallbacks in Java services. It's now in maintenance mode — Netflix moved toward adaptive concurrency limits — and libraries like resilience4j took over, but the patterns in this chapter are exactly the ones it made mainstream.
- **"The Tail at Scale" (Dean and Barroso, 2013):** at Google scale, a request that fans out to 100 servers is slow if *any one* of them is slow, so rare slowness becomes common. Their techniques include **hedged requests** — send a request to a second replica if the first hasn't answered within, say, the 95th-percentile latency, and use whichever answers first. It cuts tail latency for a small amount of extra load.


## Security

### Authentication: who are you?

**Passwords** must never be stored as plain text or a plain hash. If the database leaks, plain SHA-256 hashes of common passwords are cracked in seconds using precomputed tables and GPUs.

Store a **slow, salted hash** (bcrypt, scrypt, Argon2, or PBKDF2 with many iterations):
- **Salt:** a random value per user, stored with the hash → identical passwords produce different hashes; precomputed tables are useless.
- **Slow:** ~100 ms per guess → fine for one login, ruinous for billions of guesses.

```python
import hashlib
import hmac
import os

def hash_password(password: str, salt: bytes | None = None) -> tuple[bytes, bytes]:
    salt = salt or os.urandom(16)
    # deliberately slow
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt, digest

def check_password(password: str, salt: bytes, digest: bytes) -> bool:
    return hmac.compare_digest(hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1), digest)

salt1, d1 = hash_password("hunter2")
salt2, d2 = hash_password("hunter2")
# same password, different salt → different hash
assert d1 != d2
assert check_password("hunter2", salt1, d1) and not check_password("hunter3", salt1, d1)
```
Plus: **MFA** (TOTP app, passkeys/WebAuthn), rate limits and lockouts on login, checks against breached-password lists.

**Sessions vs tokens — how a logged-in user is recognized on each request:**

```text
Server-side session:
  login → server creates session row {id: "r4nd0m…", user_id: 42} in Redis
        → Set-Cookie: sid=r4nd0m…; HttpOnly; Secure; SameSite=Lax
  each request → look up sid in Redis → user 42
  logout / ban → delete the row → instantly invalid

JWT (stateless token):
  login → server signs a token containing {"sub": 42, "exp": now+15min, "roles": ["user"]}
  each request → verify the signature + expiry locally → no lookup needed
  but: can't be revoked before it expires (it's valid wherever the signature checks out)
```

A **JWT** is three base64url parts: `header.payload.signature`. The signature proves the server issued it and nobody changed the payload:

```python
import base64
import hashlib
import hmac
import json

def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def b64url_decode(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

# HS256 for illustration; production often uses RS256/ES256 key pairs
KEY = b"server-secret"

def issue(claims: dict) -> str:
    header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = b64url(json.dumps(claims).encode())
    sig = b64url(hmac.new(KEY, f"{header}.{payload}".encode(), hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"

def verify(token: str, now: int) -> dict:
    header, payload, sig = token.split(".")
    if json.loads(b64url_decode(header))["alg"] != "HS256":
        # never trust the token's own 'alg' blindly
        raise ValueError("unexpected algorithm")
    expected = b64url(hmac.new(KEY, f"{header}.{payload}".encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig, expected):
        raise ValueError("bad signature")
    claims = json.loads(b64url_decode(payload))
    if now >= claims["exp"]:
        raise ValueError("expired")
    return claims

token = issue({"sub": 42, "role": "user", "exp": 1_000})
assert verify(token, now=500)["sub"] == 42
h, p, s = token.split(".")
forged_payload = b64url(json.dumps({"sub": 42, "role": "admin", "exp": 1_000}).encode())
for bad, now in [(f"{h}.{forged_payload}.{s}", 500), (token, 1_000)]:
    try:
        verify(bad, now); assert False
    except ValueError:
        # tampered role and expired token both rejected
        pass
```
- The payload is only **encoded, not encrypted** — anyone can read it. Never put secrets in a JWT.
- With **RS256/ES256**, only the auth server holds the private key; every service verifies with the public key from a **JWKS** endpoint; keys rotate via the `kid` header.
- **Revocation:** short-lived access tokens (5–15 min) + long-lived **refresh tokens** (stored server-side, rotated on use, revocable). Emergency denylist by token ID (`jti`) in Redis.
- Store tokens in **HttpOnly, Secure, SameSite** cookies in browsers (JavaScript can't read them, so XSS can't steal them); avoid localStorage for long-lived tokens.

### OAuth 2.0 and OpenID Connect

**OAuth 2.0** lets an app act on a user's behalf **without getting their password**. "Allow PhotoPrint to read your Google Photos?" → PhotoPrint gets a scoped token, never your Google password. **OpenID Connect (OIDC)** adds login on top: an **ID token** that says who the user is ("Sign in with Google").

**Authorization Code flow with PKCE** (the right flow for web and mobile apps):

```text
1. App generates a random code_verifier, sends its SHA-256 (code_challenge) when redirecting:
   → accounts.google.com/authorize?client_id=…&scope=photos.read&code_challenge=…&redirect_uri=…
2. User logs in at Google (the app never sees the password) and approves the scopes
3. Google redirects back: redirect_uri?code=ONE_TIME_CODE
4. App's backend exchanges code + code_verifier for tokens:  POST /token
   Google checks SHA-256(code_verifier) == code_challenge  → issues access token (+ refresh, + ID token)
5. App calls the Photos API with "Authorization: Bearer <access token>"
```
**PKCE** stops an attacker who intercepts the one-time code (e.g., a malicious app registered for the same redirect) from using it: they don't have the `code_verifier`.

```python
import base64
import hashlib
import secrets

code_verifier = secrets.token_urlsafe(64)                    # kept secret by the app
code_challenge = base64.urlsafe_b64encode(hashlib.sha256(code_verifier.encode()).digest()).rstrip(b"=").decode()

def token_endpoint(received_verifier: str, stored_challenge: str) -> bool:
    computed = base64.urlsafe_b64encode(hashlib.sha256(received_verifier.encode()).digest()).rstrip(b"=").decode()
    return secrets.compare_digest(computed, stored_challenge)

assert token_endpoint(code_verifier, code_challenge)                   # legitimate app
# attacker with a stolen code
assert not token_endpoint(secrets.token_urlsafe(64), code_challenge)
```
**Client Credentials flow:** service-to-service, no user involved — a service authenticates with its own credentials to get a token.

### Authorization: what are you allowed to do?

- **RBAC (role-based):** permissions attached to roles; users get roles. `admin → {orders:refund, users:ban}`; `support → {orders:read}`.
- **ABAC (attribute-based):** rules over attributes: "a doctor can read a patient record if they're in the same hospital and on the care team".
- **Ownership checks (the most commonly missed):** RBAC says "customers can read orders"; you still must check **this** order belongs to **this** customer.

```text
GET /orders/43 as user 42
  authenticated? yes      has role customer? yes
  order 43 belongs to user 42? NO → 403 (or 404 to avoid revealing it exists)
Skipping this check = "IDOR" (insecure direct object reference):
change the ID in the URL, read anyone's order.
```
Enforce authorization **on the server, on every request**, close to the data — never because "the UI hides the button".

### Protecting data

- **In transit:** TLS everywhere, including inside the data center; **mTLS** between services ([TLS (HTTPS)](networking.md#tls-https)).
- **At rest:** disk/database encryption with keys in a KMS. **Envelope encryption:** each file/row encrypted with its own data key; data keys encrypted by a master key that never leaves the KMS → rotating the master key doesn't require re-encrypting all data.
- **Secrets** (DB passwords, API keys) in a secret manager (Vault, AWS Secrets Manager), injected at runtime, rotated — never in code, images, or logs.
- **PII:** collect the minimum, mask it in logs, define retention, support deletion requests (GDPR "right to be forgotten").
- **Multi-tenancy:** every query filtered by `tenant_id` (enforce in a data-access layer or with row-level security), so one bug can't leak another customer's data.
- **Audit logs:** append-only "who did what, when" for sensitive actions (refunds, role changes, data exports).

### Common attacks and their fixes

**SQL injection** — user input becomes part of the SQL text:

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE users (id INTEGER, email TEXT, is_admin INTEGER)")
db.executemany("INSERT INTO users VALUES (?, ?, ?)", [(1, "a@x.com", 0), (2, "boss@x.com", 1)])
user_input = "nobody@x.com' OR '1'='1"

# string building
unsafe_sql = f"SELECT email FROM users WHERE email = '{user_input}'"
# leaked every row
assert len(db.execute(unsafe_sql).fetchall()) == 2

# parameterized
safe = db.execute("SELECT email FROM users WHERE email = ?", (user_input,))
# input treated as data
assert safe.fetchall() == []
```

| Attack | What happens | Fix |
|---|---|---|
| **SQL injection** | Input changes the query (above) | Parameterized queries / ORM; least-privilege DB users |
| **XSS** (cross-site scripting) | Attacker's `<script>` stored in a comment runs in other users' browsers, steals data/tokens | Escape output by context; Content-Security-Policy; HttpOnly cookies |
| **CSRF** (cross-site request forgery) | A malicious site makes your logged-in browser send `POST /transfer` with your cookies | SameSite cookies; CSRF tokens; require custom headers for APIs |
| **SSRF** | Your server fetches a user-supplied URL like `http://169.254.169.254/` (cloud metadata) and leaks credentials | Allowlist outbound hosts; block internal IP ranges; separate egress proxy |
| **IDOR / broken access control** | Changing `/orders/43` to `/orders/44` shows someone else's order | Ownership checks on every object access |
| **Credential stuffing** | Leaked passwords from other sites tried on yours | Rate limiting, MFA, breached-password checks, bot detection |
| **Mass assignment** | Client sends `{"is_admin": true}` in a profile update and it's saved | Allowlist updatable fields |
| **DDoS** | Traffic floods exhaust bandwidth/servers | CDN/WAF at the edge, anycast, rate limits, autoscaling, cache aggressively |

### Breaches worth learning from

- **Capital One, 2019 — SSRF to cloud credentials.** An attacker exploited a misconfigured web application firewall to make the server send requests to the AWS instance metadata service, which returned temporary credentials with broad access to S3 buckets; data on roughly 100 million people was taken. AWS later introduced **IMDSv2**, which requires a session token obtained with a PUT request — a simple SSRF that can only make GET requests can no longer read credentials. Lessons: block internal addresses for any server-side fetch of user-supplied URLs, and give each workload the narrowest IAM permissions.
- **Equifax, 2017 — the unpatched dependency.** Attackers exploited a known vulnerability in Apache Struts, a web framework, for which a patch had been available for about two months. Personal data on around 147 million people was exposed. The lesson isn't exotic: inventory your dependencies, track vulnerabilities, and patch on a schedule — most breaches use known holes.
- **Log4Shell, 2021** — the logging-library vulnerability — is covered in the [LLD logging chapter](lld-problems.md#problem-logging-framework).


## Observability

Monitoring tells you **that** something is wrong; observability lets you find out **why** — from the outside, without deploying new code. Three main signals:

### Metrics — numbers over time

Cheap to store, great for dashboards and alerts.

```text
http_requests_total{service="orders", route="/orders", status="500"}  1,204   (counter)
http_request_duration_seconds_bucket{service="orders", le="0.5"}   98113   (histogram buckets → p99 via histogram_quantile)
db_pool_in_use{service="orders"}                                       18      (gauge)
```
- **RED method** for every service: **R**ate (requests/s), **E**rrors (failed requests/s or %), **D**uration (latency percentiles).
- **USE method** for every resource (CPU, disk, pool, queue): **U**tilization, **S**aturation (queueing), **E**rrors.
- Avoid high-cardinality labels (user_id, request_id) — each unique combination is a new time series (worked example in [Problem: Metrics, logging, and monitoring system](hld-problems.md#problem-metrics-logging-and-monitoring-system)).

**Percentiles, not averages.** An average hides the users having a terrible time:

```python
import statistics

# 2% of requests hit a slow path
latencies_ms = [40] * 980 + [3000] * 20

def percentile(values, p):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(p / 100 * len(ordered))) - 1)]

avg = statistics.mean(latencies_ms)
p50, p99 = percentile(latencies_ms, 50), percentile(latencies_ms, 99)
# average looks fine; p99 users wait 3 s
assert round(avg) == 99 and p50 == 40 and p99 == 3000

# A page that makes 20 backend calls hits the slow path at least once for ~1 - 0.98**20 ≈ 33% of page loads
assert round(1 - 0.98 ** 20, 2) == 0.33
```

### Logs — what happened, in detail

```json
{"ts": "2025-05-01T12:30:00.123Z", "level": "ERROR", "service": "orders", "trace_id": "4bf92f35…",
 "request_id": "req_8f2c", "user_id": 42, "route": "POST /orders", "error": "PaymentTimeout", "duration_ms": 2003}
```
- **Structured JSON**, not free text → searchable and aggregatable.
- Always include `trace_id`/`request_id` → jump from a log line to the full trace.
- Levels; sampling for chatty debug logs; never log secrets or full PII.
- Centralized: shipped by agents to Elasticsearch/OpenSearch, Loki, ClickHouse, or a vendor.

### Traces — one request's journey across services

```text
trace 4bf92f35  POST /orders                                     total 2,140 ms
├─ gateway             auth + routing                              12 ms
├─ order-service       create order                                40 ms
│  ├─ postgres         INSERT orders                                6 ms
│  └─ inventory-svc    reserve items                               35 ms
└─ payment-service     charge                                   2,050 ms   ◄── the slow hop
   └─ psp-api          POST /charges                            2,031 ms   (timeout + retry)
```
- Each service creates **spans** and passes the trace context (`traceparent` header) on outgoing calls.
- OpenTelemetry SDKs → Jaeger, Tempo, Zipkin, or a vendor.
- Usually **sampled** (e.g., keep 1% of normal traces, 100% of errors/slow ones).

### SLIs, SLOs, SLAs and error budgets

- **SLI (indicator):** what you measure. "Fraction of `POST /orders` requests that succeed in under 500 ms."
- **SLO (objective):** the target. "99.9% of them over 30 days."
- **SLA (agreement):** a contract with customers, with penalties — set it looser than your SLO.
- **Error budget = 1 − SLO.** 99.9% over 30 days → 0.1% of requests may fail ≈ 43 minutes of full outage. Spend it on releases and experiments; when it's exhausted, slow down and fix reliability.

```python
slo = 0.999
monthly_requests = 50_000_000
budget = int(round(monthly_requests * (1 - slo)))         # failures allowed this month
failed_so_far = 30_000
assert budget == 50_000 and failed_so_far / budget == 0.6   # 60% of the budget used

days_elapsed = 10
# >1 means you'll run out before month end
burn_rate = (failed_so_far / budget) / (days_elapsed / 30)
# alert: burning budget ~2× too fast
assert round(burn_rate, 1) == 1.8
```

### Alerting that people don't ignore

- Alert on **symptoms users feel** (SLO burn rate, error rate, latency), not every CPU spike.
- **Burn-rate alerts:** page when the budget is burning fast (e.g., 14× over 1 h); ticket when slow (e.g., 2× over 3 days).
- Every page needs an owner and a **runbook** (what to check, how to mitigate).
- **Synthetic checks:** a robot performs "log in → search → add to cart" every minute from several regions.

### Where these ideas came from

- **Distributed tracing:** Google's **Dapper** paper (2010) described tracing every request across thousands of services with low-overhead sampling. Twitter open-sourced **Zipkin** (2012) based on it; Uber built **Jaeger**. The competing open standards OpenTracing and OpenCensus merged into **OpenTelemetry** (2019), now the common way to emit traces, metrics and logs.
- **SLOs and error budgets** come from Google's **Site Reliability Engineering** book (2016), which reframed reliability as a product decision: decide how unreliable you can afford to be, and spend that budget on shipping changes.


## Architecture styles and deployment

### Monolith vs microservices

**Monolith:** one codebase, one deployable, one database.

```text
[ web layer | orders | payments | catalog | users ]  →  one process  →  one Postgres
```

**Microservices:** many small services, each owning its data, talking over the network.

```text
gateway → order-svc (orders DB) → payment-svc (payments DB) → catalog-svc (catalog DB) …
          (calls via HTTP/gRPC, events via Kafka)
```

| | Monolith | Microservices |
|---|---|---|
| Deploy | Everything together | Each service independently |
| Scale | Whole app | Hot services only (scale search 10×, leave admin at 2) |
| Data | One DB, easy joins and transactions | DB per service → no cross-service joins, sagas, eventual consistency |
| Failure | A bug can crash everything | Failures isolated — if you build timeouts/circuit breakers |
| Calls | In-process function calls (ns) | Network calls (ms) that can fail |
| Teams | Fine up to a few teams | Many teams own and ship their services independently |
| Operational cost | Low | High: service discovery, tracing, CI/CD per service, versioning |

**Practical advice:**
- Start with a **modular monolith** — clear internal modules with boundaries, one deployable.
- Split a service out when there's a real reason: a team boundary, a very different scaling profile, a reliability/security isolation need.
- Each service **owns its data**; others use its API or events — **no shared tables**, otherwise you have a distributed monolith (all the costs, none of the benefits).
- Migrating from a monolith: the **strangler fig** pattern — route one feature at a time (`/payments/*`) to a new service through the gateway until the old code can be deleted.

### Other styles

- **Event-driven:** services react to events on a log (Kafka) instead of calling each other — loose coupling, natural audit trail, harder to trace end to end ([Event-driven patterns](distributed-systems.md#event-driven-patterns)).
- **Serverless (FaaS — Lambda, Cloud Functions):** you deploy functions that run per event; pay per invocation; scales to zero and up automatically. Costs: cold starts (100 ms–seconds), execution time limits, harder local testing, lock-in. Great for spiky glue work (image resize on upload, webhooks, cron).
- **Cell-based architecture:** run several complete, independent copies of the whole stack ("cells"), each serving a slice of customers. A bad deploy or overload in one cell affects only its customers → limits blast radius. AWS recommends it in its Well-Architected guidance, and Slack described moving to a cellular architecture in 2023.

### Containers and Kubernetes (enough for HLD)

**Container:** your app + its dependencies packaged as an image, run as an isolated process (shares the host kernel, unlike a VM). Same image runs on a laptop, CI, and production.

**Kubernetes** runs containers across a cluster of machines and keeps the actual state equal to the desired state you declare:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata: {name: orders}
spec:
  replicas: 4                       # "I want 4 copies running" — K8s replaces any that die
  selector: {matchLabels: {app: orders}}
  template:
    metadata: {labels: {app: orders}}
    spec:
      containers:
        - name: orders
          image: registry.example.com/orders:1.42.0
          resources: {requests: {cpu: "500m", memory: "512Mi"}, limits: {memory: "1Gi"}}
          readinessProbe: {httpGet: {path: /ready, port: 8080}}   # gets traffic only when ready
          livenessProbe: {httpGet: {path: /health, port: 8080}}   # restarted if this fails
---
apiVersion: v1
kind: Service                       # stable name + virtual IP load-balancing over the pods
metadata: {name: orders}
spec: {selector: {app: orders}, ports: [{port: 80, targetPort: 8080}]}
```

| Object | Purpose |
|---|---|
| **Pod** | One or more containers scheduled together (the unit K8s runs) |
| **Deployment** | Desired replica count + rolling updates for stateless apps |
| **Service** | Stable DNS name and load balancing to healthy pods |
| **Ingress / Gateway** | HTTP routing from outside the cluster |
| **HPA** | Horizontal Pod Autoscaler — scales replicas on CPU/custom metrics |
| **ConfigMap / Secret** | Configuration and credentials injected into pods |
| **StatefulSet** | Stable identities and disks for stateful workloads (databases, Kafka) |

### Deployment strategies

Most outages are caused by changes. Deployment strategy is about limiting blast radius and rolling back fast.

```text
Rolling:     v1 v1 v1 v1 → v2 v1 v1 v1 → v2 v2 v1 v1 → v2 v2 v2 v2
             replace a few at a time; default in K8s; both versions run during rollout

Blue-green:  blue (v1) serves 100% │ green (v2) deployed and tested │ switch router → green 100%
             instant rollback = switch back; needs 2× capacity during the switch

Canary:      v2 gets 1% → watch error rate/latency vs v1 → 5% → 25% → 100%
             automatic rollback if metrics degrade; catches problems with real traffic, small blast radius
```

**Feature flags** separate *deploying* code from *releasing* it: the code ships dark and is turned on for 1% of users, a beta group, or one country — and turned off instantly without a deploy (kill switch). Percentage rollouts hash the user ID so each user consistently sees the same variant:

```python
import hashlib

def flag_enabled(flag: str, user_id: str, rollout_percent: int) -> bool:
    bucket = int(hashlib.sha256(f"{flag}:{user_id}".encode()).hexdigest(), 16) % 100
    return bucket < rollout_percent

users = [f"user-{i}" for i in range(10_000)]
on_5 = {u for u in users if flag_enabled("new_checkout", u, 5)}
on_20 = {u for u in users if flag_enabled("new_checkout", u, 20)}
assert 400 < len(on_5) < 600                    # ~5% of users
# increasing the rollout keeps earlier users enabled
assert on_5 <= on_20
# stable
assert flag_enabled("new_checkout", "user-7", 20) == flag_enabled("new_checkout", "user-7", 20)
```

**Database migrations without downtime — expand, migrate, contract.** During a rolling deploy, old and new code run at the same time, so every schema change must work with both. Example: rename `users.name` → `full_name`:

```text
1. EXPAND    add column full_name (nullable)                 ← old code ignores it
2. DEPLOY    new code writes BOTH name and full_name, reads name
3. BACKFILL  copy name → full_name for existing rows, in batches
4. DEPLOY    new code reads full_name (still writes both)
5. DEPLOY    stop writing name
6. CONTRACT  drop column name                                ← nothing uses it any more
```
Never do "rename column" in one step while the old code is still running — every old instance breaks instantly.

### Stories behind the trade-offs

- **Knight Capital, 1 August 2012 — a deployment that cost $440 million.** During a manual deployment of new trading code, one of eight servers wasn't updated. The new release reused an old feature flag; on that one server, the flag switched on long-dead code that started sending orders in a loop. In about 45 minutes the firm lost roughly $440 million and needed a rescue. The lessons map directly onto [Deployment strategies](#deployment-strategies): automate deployments so every server gets the same build, never reuse feature flags, remove dead code, and have a fast kill switch.
- **Amazon Prime Video, 2023 — back to a monolith.** A Prime Video team wrote about moving their video-quality monitoring service from a distributed design built on serverless functions and step functions to a single process. The orchestration overhead and the cost of passing video frames between components dominated; the consolidated service was reported to cut infrastructure cost by about 90%. It's not an argument against microservices — it's an argument for choosing the architecture per workload, which is the point of [Monolith vs microservices](#monolith-vs-microservices).
- **Kubernetes (2014)** came out of Google's experience running **Borg**, its internal cluster manager, for over a decade. Many of its ideas — declarative desired state, controllers that reconcile reality to it, pods, labels — are Borg's lessons made open source.
