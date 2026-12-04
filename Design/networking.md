# Networking, load balancing and CDN

OSI/TCP-IP, TLS, DNS, HTTP, load balancers, proxies, gateways, service discovery and CDNs.

## Contents

- [Networking fundamentals](#networking-fundamentals)
  - [OSI vs TCP/IP models and how data flows end to end](#osi-vs-tcpip-models-and-how-data-flows-end-to-end)
  - [TCP vs UDP](#tcp-vs-udp)
  - [HTTP versions](#http-versions)
  - [TLS (HTTPS)](#tls-https)
  - [DNS](#dns)
  - ["What happens when you type a URL?"](#what-happens-when-you-type-a-url)
  - [IP, ports, NAT, proxies](#ip-ports-nat-proxies)
  - [IP addressing, subnets and CIDR](#ip-addressing-subnets-and-cidr)
  - [Routing, BGP and anycast](#routing-bgp-and-anycast)
  - [TCP in depth: setup, teardown, flow and congestion control](#tcp-in-depth-setup-teardown-flow-and-congestion-control)
  - [HTTP essentials: methods, headers, cookies, CORS](#http-essentials-methods-headers-cookies-cors)
  - [Sockets, ports and connection limits](#sockets-ports-and-connection-limits)
  - [ARP, DHCP, ICMP and other helpers](#arp-dhcp-icmp-and-other-helpers)
  - [How these protocols keep evolving](#how-these-protocols-keep-evolving)
- [Load balancing, proxies, gateways, service discovery](#load-balancing-proxies-gateways-service-discovery)
  - [Why](#why)
  - [L4 vs L7](#l4-vs-l7)
  - [Algorithms](#algorithms)
  - [Health checks and high availability](#health-checks-and-high-availability)
  - [Stateless servers and sessions](#stateless-servers-and-sessions)
  - [API gateway](#api-gateway)
  - [Service discovery](#service-discovery)
  - [Autoscaling](#autoscaling)
  - [How servers handle concurrent requests](#how-servers-handle-concurrent-requests)
  - [Load balancing at very large scale](#load-balancing-at-very-large-scale)
- [CDN and edge](#cdn-and-edge)
  - [When the edge itself breaks](#when-the-edge-itself-breaks)

---

## Networking fundamentals

### OSI vs TCP/IP models and how data flows end to end

**Why two models?**
- **OSI (7 layers)** is a teaching/reference model — great for naming *where* something happens ("that's an L7 load balancer").
- **TCP/IP (4 layers)** is what the internet actually runs. Its layers map onto groups of OSI layers.

**What each layer does:**

| OSI layer | Job | Data unit | TCP/IP layer |
|---|---|---|---|
| 7 Application | What the app wants to say | Message | Application |
| 6 Presentation | Format, encode, encrypt | Data | Application |
| 5 Session | Open, keep and close conversations | Data | Application |
| 4 Transport | Process-to-process delivery: ports, reliability, ordering, flow and congestion control | Segment (TCP) / datagram (UDP) | Transport |
| 3 Network | Host-to-host delivery across networks: IP addressing, routing | Packet | Internet |
| 2 Data link | Delivery to the next device on the local network: MAC addresses | Frame | Link |
| 1 Physical | Bits as signals | Bits | Link |

**Where familiar things live:**

| OSI layer | Protocols | Devices / components |
|---|---|---|
| 7 Application | HTTP, gRPC, DNS, SMTP, WebSocket | L7 load balancer, API gateway, WAF, CDN |
| 6 Presentation | TLS (encryption), JSON/Protobuf, compression | — |
| 5 Session | Sessions, TLS session resumption | — |
| 4 Transport | TCP, UDP, QUIC | L4 load balancer, stateful firewall |
| 3 Network | IPv4, IPv6, ICMP | Router, L3 switch, NAT gateway |
| 2 Data link | Ethernet, Wi-Fi (802.11), ARP | Switch, Wi-Fi access point |
| 1 Physical | Copper, fibre, radio | NIC, cables |

**Memory trick (L7 → L1):** "All People Seem To Need Data Processing."

**Gotchas interviewers like**
- TLS doesn't fit neatly: it encrypts application data (presentation-like) but runs on top of TCP; in practice "between L7 and L4".
- QUIC is a transport protocol built on UDP, with TLS 1.3 built in; HTTP/3 runs on it.
- DNS is application layer; normally UDP port 53 (TCP for large responses and zone transfers; DNS over HTTPS/TLS exists).
- ARP (IP → MAC lookup on a local network) sits between L2 and L3.
- "L4 vs L7 load balancer" literally means which header it reads: ports/IPs vs HTTP paths/headers.

**Encapsulation: each layer wraps the one above it**

```text
Application  [ HTTP: GET /orders/42, Host: api.example.com ]
TLS          [ TLS header | encrypted(HTTP request) ]
Transport    [ TCP: port 51544 → 443, seq/ack | TLS record ]          segment
Network      [ IP: 192.168.1.20 → 93.184.216.34, TTL 64 | segment ]   packet
Data link    [ Ethernet: MAC laptop → MAC router | packet | FCS ]     frame
Physical     0101100111010...                                         bits
```
The receiver does the reverse (**decapsulation**): each layer strips its header and hands the payload up.

**End-to-end: what happens to one request (laptop → server)**

```text
Laptop ──Wi-Fi──► Home router ──► ISP routers ──► … internet …
(L7–L1)           (L3 + NAT)      (L3 hops)
        ──► Cloud edge / load balancer ──► App server
            (L4 or L7)                     (L7)
```

1. **Application:** the browser builds `GET /orders/42`. It already resolved `api.example.com` → `93.184.216.34` via DNS ([DNS](#dns)).
2. **Transport:** TCP connection to port 443 exists (3-way handshake done once), plus TLS handshake ([TLS](#tls-https)). The HTTP bytes are encrypted, split into segments sized to fit the path (**MSS** — usually ~1,460 bytes on Ethernet's 1,500-byte **MTU**), numbered with sequence numbers.
3. **Network:** each segment goes into an IP packet: source = laptop's private IP, destination = server's public IP, TTL = 64.
4. **Data link:** the destination isn't on the local network, so the laptop sends the frame to its **default gateway** (the home router). It finds the router's MAC address with **ARP**, then sends the frame over Wi-Fi.
5. **Home router (NAT):** rewrites the source private IP:port to its public IP and a new port, remembers the mapping (so replies come back to the right laptop), and forwards.
6. **Routers across the internet:** each hop reads only the **IP header**, looks up the destination in its routing table (routes learned via **BGP** between networks), decrements TTL (TTL 0 → dropped, which is how `traceroute` works), and **rewrites the L2 header** for the next link. IP addresses stay the same end to end; MAC addresses change every hop.
7. **Cloud edge / load balancer:**
   - An **L4 LB** looks at IP + port and forwards the TCP connection to a backend (often without decrypting).
   - An **L7 LB** terminates TCP and TLS, reads the HTTP request (path, headers, cookies), picks a backend, and opens/reuses a separate connection to it.
8. **Server:** NIC receives the frame → kernel strips Ethernet and IP headers → TCP reassembles segments in order (requests retransmission of missing ones, sends ACKs) → delivers bytes to the process listening on port 443 (or the LB's backend port) → TLS decrypts → the web framework parses HTTP → your handler runs.
9. **Response:** travels back the same way with the roles reversed; the home router uses its NAT table to send it to the laptop.

**Why this matters in design discussions**

| Situation | Layer reasoning |
|---|---|
| Routing `/api` vs `/static` to different services | Needs L7 (HTTP path) → L7 LB or API gateway |
| Millions of long-lived WebSocket/TCP connections, raw throughput | L4 LB is cheaper per connection |
| Real-time video/gaming tolerating some loss | UDP (or QUIC) instead of TCP to avoid head-of-line blocking |
| Slow first request from far away | TCP + TLS handshakes cost round trips → keep-alive, connection pooling, TLS resumption, HTTP/3, CDN edge termination |
| Packet loss on mobile | TCP retransmits stall the whole stream; QUIC isolates streams and survives network changes |
| "Large requests fail but small ones work" | MTU/fragmentation issues (e.g., blocked ICMP breaking path MTU discovery) |
| Blocking an attacker IP vs a malicious payload | Firewall/security group (L3/L4) vs WAF (L7) |

### TCP vs UDP

| | TCP | UDP |
|---|---|---|
| Connection | 3-way handshake (SYN → SYN-ACK → ACK) | None |
| Delivery | Reliable, ordered, retransmits lost packets | Best effort, may drop/reorder |
| Flow/congestion control | Yes (slows down when network is congested) | No |
| Overhead | Higher (handshake, headers, ACKs) | Lower |
| Use for | Web, APIs, DBs, file transfer | Video calls, gaming, DNS, live streaming, QUIC |

- **Head-of-line blocking:** in TCP one lost packet delays everything behind it in that connection.
- Connection setup costs a round trip (plus TLS). That's why we reuse connections (keep-alive, pooling).

### HTTP versions

- **HTTP/1.1:** one request at a time per connection (pipelining unused in practice) → browsers open ~6 connections per host. Text headers.
- **HTTP/2:** many streams **multiplexed** over one TCP connection, binary framing, header compression (HPACK), server push (deprecated). Still TCP head-of-line blocking.
- **HTTP/3:** runs over **QUIC (UDP)**. Streams are independent (no TCP HOL blocking), faster handshakes (0-RTT/1-RTT), connection migration (phone switches Wi-Fi → 4G without reconnecting).

Which status code to use when is covered with examples in [REST](api-design.md#rest).

### TLS (HTTPS)

#### What TLS gives you

- **Encryption:** eavesdroppers on Wi-Fi/ISP see random bytes, not your request.
- **Integrity:** if anyone changes a byte in transit, the receiver detects it and drops the connection.
- **Authentication:** you're really talking to `api.example.com`, not an impostor — proven with a **certificate**.

#### Three pieces, three jobs

| Piece | Job | Speed |
|---|---|---|
| **Certificate** (signed by a Certificate Authority) | Proves the server's identity. Contains the domain name and the server's **public key**, signed by a CA your device already trusts | Used once per connection |
| **Key exchange** (Diffie-Hellman, ECDHE) | Lets both sides create the **same secret key** without ever sending it | Used once per connection |
| **Symmetric cipher** (AES-GCM / ChaCha20) | Encrypts and decrypts all actual data with that shared key, and detects tampering | Fast — used for every byte |

The certificate does **not** decrypt your data. It only proves who the server is. The data key is created fresh for every connection.

#### The TLS 1.3 handshake, step by step

```text
 Browser (client)                         Server (api.example.com)
 has: trusted root CAs                    has: certificate + private key
      (built into OS/browser)                  (cert = its public key, signed
                                               by an intermediate CA, signed
                                               by a root CA)

 1. ClientHello ─────────────────────────────►
    "TLS 1.3; I support AES-GCM, ChaCha20;
     my temporary DH public value is A"

 ◄───────────────────────────── 2. ServerHello
    "Use AES-GCM. My temporary DH value is B"

 ── both compute the SAME secret from A and B ──
 ── from here on, the handshake is encrypted ──

 ◄───────────────────────── 3. Certificate chain
 ◄───────────────────────── 4. CertificateVerify
    (a signature over the whole handshake so far,
     made with the server's PRIVATE key)
 ◄───────────────────────── 5. Finished

 6. Client checks:
    ✓ the chain ends at a root CA it trusts
    ✓ the certificate is for "api.example.com", not expired, not revoked
    ✓ the signature from step 4 verifies with the PUBLIC key inside the certificate
      → only the real owner of the private key could have produced it

 7. Finished ────────────────────────────────────────────────►
 ── both derive application keys (symmetric) from the same shared secret ──

 8. GET /orders/42 encrypted with AES-GCM ═══════════════════►  decrypts with the same key
 ◄═══════════════════════════════  response encrypted with AES-GCM
```
One round trip (steps 1–2) before encrypted application data can flow (plus the TCP handshake before it, unless using QUIC/HTTP/3, which combines them).

#### How both sides get the same key without sending it (Diffie-Hellman, toy numbers)

```text
Public, everyone can see:   p = 23, g = 5

Client picks secret a = 6                   Server picks secret b = 15
A = 5^6 mod 23 = 8    ── sends 8 ──►
                      ◄── sends 19 ──       B = 5^15 mod 23 = 19

Client: 19^6 mod 23 = 2                     Server: 8^15 mod 23 = 2
→ both have the secret 2. It never crossed the network.
  An eavesdropper sees 23, 5, 8 and 19 but can't compute 2 without a or b
  (with real-size numbers / elliptic curves this is infeasible).
```
The shared secret goes through a key-derivation function (HKDF) to produce the actual AES keys.

```python
p, g = 23, 5
a, b = 6, 15                                   # each side's private random number
A, B = pow(g, a, p), pow(g, b, p)              # public values sent over the network
assert (A, B) == (8, 19)
assert pow(B, a, p) == pow(A, b, p) == 2       # same shared secret on both sides
```

#### How data is then encrypted

```text
Client:  "GET /orders/42"  ──AES-GCM(key K, nonce)──►  8f3a91c7e2…  + auth tag   (on the wire)
Server:  8f3a91c7e2… + tag ──AES-GCM(key K, nonce)──►  "GET /orders/42"          (tag checked first)
```
- **Same key on both sides** = symmetric encryption → fast (hardware-accelerated AES).
- The **auth tag** detects any modification; a tampered record fails decryption.
- Each direction uses its own key, and every record its own nonce.

#### Things interviewers ask

- **"Doesn't the server encrypt the session key with its public key?"** That was TLS 1.2's RSA key exchange; TLS 1.3 removed it. With RSA key exchange, anyone who recorded your traffic and later stole the server's private key could decrypt **all past sessions**. With temporary DH keys, past sessions stay safe — **forward secrecy**.
- **Why not encrypt everything with public-key crypto?** It's ~1000× slower than AES. So: asymmetric for identity and key setup, symmetric for data.
- **How does the browser trust the CA?** Root CA certificates ship with the OS/browser. The server sends its own cert + intermediates; the browser builds the chain up to a trusted root.
- **TLS termination:** a load balancer/CDN holds the certificate and private key, does the handshake with the user, and forwards plain HTTP (or a new TLS connection) to backends. Pros: offloads crypto, enables L7 routing and caching. Cons: traffic behind it is unencrypted unless you re-encrypt.
- **mTLS (mutual TLS):** the client also presents a certificate and the server verifies it → used for service-to-service authentication in a service mesh.
- **Session resumption / 0-RTT:** a returning client reuses keys from an earlier session and can send data in its first message. Catch: 0-RTT data can be **replayed** by an attacker, so only allow it for idempotent requests (GET).
- **Certificate expiry** is a classic outage cause → automate renewal (ACME / Let's Encrypt) and alert well before expiry.

### DNS

- Turns `api.example.com` into an IP.
- Resolution: browser cache → OS cache → **recursive resolver** (ISP/8.8.8.8) → root server → TLD server (`.com`) → **authoritative** server for `example.com` → answer cached per **TTL**.
- Records: A (IPv4), AAAA (IPv6), CNAME (alias), MX (mail), TXT, NS.
- **DNS-based load balancing / GeoDNS:** return different IPs per region or by health (Route 53 latency routing).
- Low TTL = faster failover but more DNS queries. Clients and resolvers sometimes ignore TTLs → DNS failover is slow (minutes).

### "What happens when you type a URL?"

Short version below; the packet-level version is in [OSI vs TCP/IP models and how data flows end to end](#osi-vs-tcpip-models-and-how-data-flows-end-to-end).

1. DNS lookup → IP.
2. TCP handshake (or QUIC) + TLS handshake.
3. HTTP request → CDN edge (cache hit → return) → load balancer → app server.
4. App server → cache/DB/other services → builds response.
5. Response → browser parses HTML → fetches CSS/JS/images (mostly from CDN) → renders.

### IP, ports, NAT, proxies

- **Private IPs** (10.x, 172.16–31.x, 192.168.x) inside networks; **NAT** maps many private IPs to one public IP.
- A **port** identifies a process on a host (443 HTTPS, 5432 Postgres, 6379 Redis).
- **Forward proxy:** sits in front of *clients* (corporate proxy, hides client identity).
- **Reverse proxy:** sits in front of *servers* (Nginx/Envoy): TLS termination, routing, caching, compression, hides backend topology.

### IP addressing, subnets and CIDR

*Asked occasionally (more in networking/infra roles). Know the basics; skip the bit-twiddling unless asked.*

- An **IPv4 address** is 32 bits, written as four bytes: `192.168.1.20`. **IPv6** is 128 bits (`2001:db8::1`) because IPv4's ~4.3 billion addresses ran out.
- **CIDR notation** `10.0.0.0/16` = "the first 16 bits are the network, the rest identify hosts" → 2^16 = 65,536 addresses.
- **Subnet:** a slice of a network. In the cloud you carve a VPC (`10.0.0.0/16`) into subnets per availability zone and tier:

```text
VPC 10.0.0.0/16
├── public  subnet 10.0.1.0/24  (load balancers, NAT gateway)       256 addresses
├── private subnet 10.0.2.0/24  (app servers — no public IPs)
└── private subnet 10.0.3.0/24  (databases — only app subnet may connect)
```
- **Private ranges** (not routable on the internet): `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`. Machines in them reach the internet through **NAT**.
- Why it matters in design: security groups and firewall rules are written in CIDR ("allow 5432 only from 10.0.2.0/24"), and you must plan ranges so VPCs you later connect (peering, VPN) don't overlap.

```python
import ipaddress

vpc = ipaddress.ip_network("10.0.0.0/16")
subnets = list(vpc.subnets(new_prefix=24))                   # carve /24s out of the /16
assert vpc.num_addresses == 65_536 and len(subnets) == 256
app = subnets[2]
assert str(app) == "10.0.2.0/24" and app.num_addresses == 256
assert ipaddress.ip_address("10.0.2.57") in app               # firewall rule check
assert ipaddress.ip_address("10.0.3.57") not in app
assert ipaddress.ip_address("192.168.1.20").is_private and not ipaddress.ip_address("8.8.8.8").is_private
assert vpc.overlaps(ipaddress.ip_network("10.0.128.0/17"))    # peering would conflict
```

### Routing, BGP and anycast

*Asked rarely in SDE interviews; worth knowing for outages and CDNs.*

- **Routing:** each router has a table "destination prefix → next hop". It forwards a packet toward the **most specific** matching prefix (longest prefix match).
- **Autonomous systems (AS):** the internet is ~tens of thousands of independently run networks (ISPs, clouds, large companies). **BGP** (Border Gateway Protocol) is how they announce to each other "I can reach these IP prefixes".
- **Anycast:** many servers worldwide announce the **same** IP; BGP sends each user to the nearest one. Used by CDNs and public DNS (Cloudflare's 1.1.1.1, Google's 8.8.8.8) — one address, served from hundreds of locations, and it soaks up DDoS traffic by spreading it.

**In the real world — Facebook's 2021 outage:** on 4 October 2021, a configuration change during maintenance cut Facebook's backbone. Their DNS servers, designed to stop announcing their BGP routes when they couldn't reach the data centers, did exactly that — so the rest of the internet could no longer find facebook.com, Instagram or WhatsApp for about six hours. Engineers also lost the internal tools they'd use to fix it, and had to get physical access to equipment. Lesson used in interviews: your recovery tools must not depend on the system that's down.

### TCP in depth: setup, teardown, flow and congestion control

*Commonly asked — especially the handshake, TIME_WAIT, and "why TCP is slow on lossy links".*

**Connection setup (3-way handshake):**

```text
Client                                   Server
  │ SYN, seq=x            ──────────►     │   "I want to talk; my numbers start at x"
  │ ◄──────────  SYN-ACK, seq=y, ack=x+1  │   "OK; mine start at y; got your x"
  │ ACK, ack=y+1          ──────────►     │   connection ESTABLISHED (1 round trip before data)
```
- **Why 3 messages and not 2?** Both sides must confirm the other received their starting sequence number; it also protects against old duplicate SYNs from a previous connection creating a ghost connection.
- **SYN flood attack:** an attacker sends millions of SYNs and never completes the handshake, filling the server's half-open connection queue. Defense: **SYN cookies** (the server encodes state in its sequence number instead of storing it).

**Reliable delivery:** every byte has a sequence number; the receiver ACKs what it got; unacknowledged data is retransmitted after a timeout or after 3 duplicate ACKs (fast retransmit). The receiver reorders out-of-order segments, so the application always sees an ordered **byte stream**.

**TCP is a byte stream, not a message stream.** Two `send()` calls of 10 bytes can arrive as one 20-byte `recv()`, or as 7 + 13. Every protocol on TCP must add **framing** (length prefix, delimiter, or HTTP's Content-Length):

```python
import socket
import struct

def send_msg(sock, payload: bytes):
    sock.sendall(struct.pack("!I", len(payload)) + payload)     # 4-byte length prefix

def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("peer closed")
        buf += chunk
    return buf

def recv_msg(sock) -> bytes:
    (length,) = struct.unpack("!I", recv_exact(sock, 4))
    return recv_exact(sock, length)

# a connected stream pair, no network needed
a, b = socket.socketpair()
a.sendall(b"hello"); a.sendall(b"world")
# the two sends usually arrive merged
merged = b.recv(100)
# boundaries are NOT preserved
assert merged in (b"helloworld", b"hello")
if merged == b"hello":
    b.recv(100)
send_msg(a, b"order:42"); send_msg(a, b"order:43")
# framing restores message boundaries
assert recv_msg(b) == b"order:42" and recv_msg(b) == b"order:43"
a.close(); b.close()
```

**Connection teardown and TIME_WAIT:**

```text
Active closer                         Passive closer
  │ FIN      ──────────►              │  "I'm done sending"
  │ ◄──────────  ACK                   │
  │ ◄──────────  FIN                   │  "me too"
  │ ACK      ──────────►              │
  │ TIME_WAIT for 2 × MSL (often 60 s) │
```
- The side that closes first sits in **TIME_WAIT** so late packets from the old connection can't be mistaken for a new one using the same ports.
- **Gotcha in production:** a service that opens a new outbound connection per request (to a DB or another service) accumulates tens of thousands of sockets in TIME_WAIT and can run out of **ephemeral ports** (~28K–64K per destination IP:port). Fix: **connection pooling / keep-alive** — reuse connections.

**Flow control (protect the receiver):** the receiver advertises a **window** — how many bytes it can buffer. The sender never has more than that in flight. A slow consumer → window shrinks → sender slows.

**Congestion control (protect the network):**
- **Slow start:** start with a small congestion window (cwnd ≈ 10 segments), double it every round trip.
- **Congestion avoidance:** after a threshold, grow by ~1 segment per round trip (additive increase).
- **On loss:** cut the window (multiplicative decrease — AIMD). This sawtooth is how millions of flows share links fairly.
- Modern algorithms: **CUBIC** (Linux default for years), **BBR** (Google, 2016) which models bandwidth and RTT instead of reacting only to loss — big gains on lossy, long-distance links.

```python
def cwnd_trace(rtts: int, loss_at: set, ssthresh: int = 64, start: int = 10) -> list[int]:
    cwnd, trace = start, []
    for t in range(rtts):
        trace.append(cwnd)
        # loss detected: multiplicative decrease
        if t in loss_at:
            ssthresh = max(2, cwnd // 2)
            cwnd = ssthresh
        elif cwnd < ssthresh:
            cwnd = min(cwnd * 2, ssthresh)                # slow start: exponential
        else:
            # congestion avoidance: additive
            cwnd += 1
    return trace

t = cwnd_trace(12, loss_at={6})
assert t[:4] == [10, 20, 40, 64]                         # exponential until ssthresh
# +1 per RTT, then halved after loss
assert t[4:7] == [65, 66, 67] and t[7] == 33
```

**Why this matters in design:**
- A new connection starts slow (handshake + slow start) → **reuse connections** (keep-alive, pools, HTTP/2 multiplexing) for latency.
- Long-distance + packet loss hurts TCP throughput → CDNs terminate connections close to users; QUIC/HTTP/3 avoids TCP head-of-line blocking.
- **Nagle's algorithm** batches small writes; for latency-sensitive protocols (games, trading, RPC) set `TCP_NODELAY`.

### HTTP essentials: methods, headers, cookies, CORS

*Commonly asked: cookies vs tokens, and CORS.*

**Anatomy of a request and response:**

```http
POST /v1/cart/items HTTP/1.1
Host: api.shop.example
Cookie: sid=r4nd0m
Content-Type: application/json
Origin: https://shop.example

{"sku": "tee", "qty": 1}
```
```http
HTTP/1.1 201 Created
Set-Cookie: sid=r4nd0m; HttpOnly; Secure; SameSite=Lax; Max-Age=86400
Content-Type: application/json
Access-Control-Allow-Origin: https://shop.example
Access-Control-Allow-Credentials: true

{"items": 3}
```

**Cookies:** small values the browser stores and sends back automatically to the same site.
- `HttpOnly`: JavaScript can't read it (protects session IDs from XSS).
- `Secure`: only sent over HTTPS.
- `SameSite` controls cross-site sending, and is the main CSRF defence:
  - `Strict`: never sent on cross-site requests.
  - `Lax`: sent only on top-level GET navigations — clicking a link to your site — so a cross-site form POST arrives without the cookie. Chromium browsers assume `Lax` when the attribute is missing; Firefox and Safari don't, so always set `SameSite` explicitly.
  - `None`: always sent; requires `Secure`. Needed for genuinely cross-site use (embedded widgets, some SSO flows).
- Cookies are per-domain and sent on every request — keep them small.

**CORS (cross-origin resource sharing) — what it really is:**
- Browsers enforce the **same-origin policy**: JavaScript from `https://shop.example` may not read responses from `https://api.shop.example` (different origin = scheme + host + port) unless that server says so.
- CORS is how the **server** opts in, using response headers. It protects **users** from malicious sites reading their data; it is **not** server-side security (curl ignores it).

```text
"Simple" request (GET, or POST with form content types):
  browser sends it with Origin: https://shop.example
  server replies with Access-Control-Allow-Origin: https://shop.example → JS may read the response

"Preflighted" request (PUT/DELETE, JSON body, custom headers like Authorization):
  1. browser sends OPTIONS /v1/cart/items
        Origin: https://shop.example
        Access-Control-Request-Method: POST
        Access-Control-Request-Headers: content-type, authorization
  2. server replies 204
        Access-Control-Allow-Origin: https://shop.example
        Access-Control-Allow-Methods: GET, POST, DELETE
        Access-Control-Allow-Headers: content-type, authorization
        Access-Control-Max-Age: 600            ← cache this answer for 10 min
  3. only now the browser sends the real POST
```
- Common bug: `Access-Control-Allow-Origin: *` together with cookies — browsers reject that combination; you must echo a specific allowed origin and send `Access-Control-Allow-Credentials: true`.
- Performance: preflights add a round trip → set `Access-Control-Max-Age`, or serve the API from the same origin (`shop.example/api`) via the gateway.

**Other headers worth knowing:** `Cache-Control`/`ETag` (see [REST](api-design.md#rest)), `Authorization: Bearer …`, `Content-Encoding: gzip`/`br` (compression), `Accept`/`Content-Type` (content negotiation), `X-Request-Id`/`traceparent` (tracing), `Strict-Transport-Security` (force HTTPS).

### Sockets, ports and connection limits

*Asked moderately, usually as "how many connections can one server hold?"*

- A **TCP connection** is identified by the 4-tuple (source IP, source port, destination IP, destination port). A server listening on port 443 can therefore hold far more than 65,535 connections — each client contributes a different (IP, port).
- What actually limits concurrent connections: **file descriptors** (each socket is one; raise `ulimit -n`), **memory** per connection (kernel buffers + your app's per-connection state), and the **concurrency model** (a thread per connection runs out of memory long before an event loop does — see [How servers handle concurrent requests](#how-servers-handle-concurrent-requests)).
- The **C10K problem** (handling 10,000 concurrent connections, framed in 1999) was solved by event-driven I/O (`epoll`/`kqueue`); servers now hold millions of mostly-idle connections (chat, push).
- **Ephemeral port exhaustion** is the opposite problem — too many *outbound* connections from one machine to one destination (see TIME_WAIT above). Fix with pooling and keep-alive.

### ARP, DHCP, ICMP and other helpers

*Rarely asked in SDE rounds — one line each is enough.*

- **ARP:** "who has IP 192.168.1.1? tell me your MAC address" — maps IP → MAC on a local network.
- **DHCP:** a new device asks the network for an IP address, subnet mask, gateway and DNS server.
- **ICMP:** control messages — `ping` (echo request/reply), "destination unreachable", "TTL exceeded" (which `traceroute` uses to discover each hop).
- **NTP:** clock synchronization (and why clocks still drift — see [Time and ordering](distributed-systems.md#time-and-ordering)).
- **Proxy protocols:** `X-Forwarded-For` (original client IP through proxies), PROXY protocol for L4 load balancers.

### How these protocols keep evolving

- **QUIC and HTTP/3:** Google built QUIC (around 2012–2013) to cut connection setup time and avoid TCP head-of-line blocking for Chrome and its services; it was standardized by the IETF, with HTTP/3 published as RFC 9114 in 2022. Its user-space implementation also let browsers and servers ship transport improvements without waiting for OS kernel updates.
- **TLS 1.3** (RFC 8446, 2018) cut the handshake from two round trips to one and removed RSA key exchange — forcing forward secrecy everywhere.
- **BBR congestion control** was deployed by Google on its services (including YouTube) around 2016, improving throughput on lossy, high-latency networks where loss-based algorithms back off too much.


## Load balancing, proxies, gateways, service discovery

### Why

One server can handle maybe a few thousand requests per second and will eventually crash or be redeployed. So you run **many identical servers** and put a **load balancer (LB)** in front:

```text
                       ┌──► app-1  (healthy)
Users ──► Load balancer├──► app-2  (healthy)
     one public IP     ├──► app-3  (failing health checks → no traffic)
                       └──► app-4  (just added by autoscaling)
```

The LB gives you:
- **Scale:** add servers to handle more traffic.
- **Availability:** a dead server stops getting traffic within seconds.
- **Zero-downtime deploys:** take servers out one at a time, update, put back.
- **One stable address** for clients while servers come and go.

### L4 vs L7

The difference is **how much of the request the LB reads** (layers from [OSI vs TCP/IP models and how data flows end to end](#osi-vs-tcpip-models-and-how-data-flows-end-to-end)).

**L4 (transport) LB** sees only IPs and ports. It picks a backend when a TCP connection opens and then just shovels bytes back and forth.

```text
Client ──TCP SYN to 203.0.113.10:443──► L4 LB: "new connection → app-2" ──► app-2
       (all bytes of this connection, still encrypted, go to app-2)
```

**L7 (application) LB** terminates the connection, decrypts TLS, reads the HTTP request, then decides:

```text
Client ──HTTPS──► L7 LB: decrypt, read "GET /api/orders/42, Cookie: …, Host: api.example.com"
                    ├─ path /api/*    → api servers
                    ├─ path /static/* → static servers / CDN origin
                    └─ header X-Canary: 1 → canary pool
                  then opens (or reuses) its own connection to the chosen backend
```

| | L4 | L7 |
|---|---|---|
| Reads | IP, port | URL path, host, headers, cookies, body |
| Can do | Fast forwarding, any TCP/UDP protocol | Path/host routing, TLS termination, retries, header rewriting, auth, rate limits, compression, caching |
| Cost | Very cheap per connection | More CPU (TLS, HTTP parsing) |
| Balances | Connections | Individual requests (better for HTTP/2 and gRPC, where one connection carries many requests) |
| Examples | AWS NLB, LVS, Maglev | AWS ALB, Nginx, Envoy, HAProxy (can do both) |

**Common setup:** an L4 LB at the edge (huge throughput, DDoS absorption) in front of a fleet of L7 proxies that do the smart routing.

### Algorithms

| Algorithm | How it picks | Good for | Weakness |
|---|---|---|---|
| **Round robin** | Next server in order | Identical servers, short similar requests | Ignores load |
| **Weighted round robin** | Bigger servers get more turns | Mixed machine sizes; canary (send 5%) | Static weights |
| **Least connections** | Server with fewest active connections | Long or uneven requests, WebSockets | Needs shared state across LB nodes |
| **Least response time** | Lowest recent latency | Mixed workloads | Can herd onto a server that's fast because it's failing fast |
| **Power of two choices** | Pick 2 random servers, send to the less loaded | Large fleets; almost as good as least-connections, no global state | — |
| **Hash (IP / consistent hashing)** | `hash(key) → server` | Cache locality (same user → same cache server), sticky behaviour | Uneven if keys are skewed |

Why least-connections matters — a runnable simulation where some requests are 50× slower than others:

```python
import random
from itertools import cycle

def simulate(pick, servers=5, requests=20_000, seed=7):
    rng = random.Random(seed)
    busy_until = [0.0] * servers          # time each server finishes its queued work
    active = [[] for _ in range(servers)]
    worst_wait = 0.0
    for t in range(requests):
        now = t * 0.01
        for s in range(servers):          # drop finished requests
            active[s] = [end for end in active[s] if end > now]
        s = pick(active, rng)
        duration = 2.0 if rng.random() < 0.02 else 0.04     # 2% of requests are slow
        start = max(now, busy_until[s])
        worst_wait = max(worst_wait, start - now)
        busy_until[s] = start + duration
        active[s].append(busy_until[s])
    return worst_wait

rr = cycle(range(5))
round_robin = lambda active, rng: next(rr)
least_conn = lambda active, rng: min(range(5), key=lambda s: len(active[s]))
def two_choices(active, rng):
    a, b = rng.sample(range(5), 2)
    return a if len(active[a]) <= len(active[b]) else b

w_rr, w_lc, w_p2 = simulate(round_robin), simulate(least_conn), simulate(two_choices)
# load-aware picking avoids queueing behind slow requests
assert w_lc < w_rr and w_p2 < w_rr
```

Round robin keeps sending requests to a server that's stuck on a slow request; load-aware algorithms route around it.

### Health checks and high availability

**Active health checks:** the LB calls each backend every few seconds:

```text
LB → app-3: GET /health  (timeout 2 s)
   fail, fail, fail (3 in a row)  → mark DOWN, stop routing
   ok, ok (2 in a row)            → mark UP, resume routing
```

**Passive health checks:** the LB notices real requests failing (connection refused, 5xx) and ejects the server temporarily (Envoy's "outlier detection").

**Liveness vs readiness** (two different questions):
- **Liveness:** "is the process alive?" — if not, restart it.
- **Readiness:** "can it serve traffic right now?" — DB connected, caches warmed, not shutting down. Not ready → keep it alive but send no traffic.
- A bad readiness check that calls the database can take **every** server out of rotation when the database blips → keep checks cheap and local, or degrade instead of failing.

**Graceful shutdown during deploys:** mark not-ready → LB stops sending new requests → finish in-flight requests (e.g., up to 30 s) → exit. Otherwise every deploy drops requests.

**The LB itself must not be a single point of failure:**
- Managed LBs (AWS ALB/NLB, GCP LB) are redundant across zones by design.
- Self-hosted: two LB machines share a **virtual IP**; if the active one dies, the standby takes over the IP (keepalived/VRRP). Or run several LBs behind DNS / anycast.

### Stateless servers and sessions

**Stateful (bad for scaling):** the user's session (logged-in user, cart) lives in app-2's memory.

```text
Request 1 → app-2 (session created in app-2 memory)
Request 2 → app-4 → "who are you?" → logged out   ✗
app-2 crashes → every session on it is lost       ✗
```

**Sticky sessions** (the LB always sends a user to the same server, via a cookie) patch this but cause uneven load and still lose sessions on crash.

**Stateless (good):** keep app servers free of per-user state:
- Session data in a shared store (Redis): the cookie holds a random session ID; any server looks it up.
- Or a signed token (JWT) that carries the claims itself — no lookup needed.
- Uploaded files go to object storage, not the server's disk.

Now any server can handle any request, autoscaling can add/remove servers freely, and a crash loses nothing.

### API gateway

A reverse proxy specialised for APIs, sitting between clients and many microservices:

```text
Mobile/Web ──► API Gateway ──┬─► /users/*    → user-service
                             ├─► /orders/*   → order-service
                             └─► /payments/* → payment-service
   gateway handles for every request:
   TLS termination · authentication (verify JWT/API key) · rate limiting per client
   · request validation · routing · request/response transformation · metrics & logs
```

- Services don't each re-implement auth and rate limiting.
- Clients see one domain and one API surface; internal service boundaries can change freely.
- Risks: it's on every request's path → must be highly available and fast; don't put business logic in it (it becomes a bottleneck team-wise too).
- **Reverse proxy vs API gateway vs LB:** an LB spreads load; a reverse proxy adds TLS/caching/routing; an API gateway adds API concerns (auth, keys, quotas). Products like Envoy, Nginx and Kong blur the lines.

### Service discovery

In a dynamic environment, service instances come and go and their IPs change. How does order-service find payment-service?

```text
payment-service instance starts → registers "payment-service = 10.0.3.17:8080" in the registry
                                  (and renews it with heartbeats; if it dies, the entry expires)

order-service wants payment-service:
  Client-side discovery:  ask registry → get [10.0.3.17, 10.0.5.2] → pick one itself (client-side LB)
  Server-side discovery:  call "payment-service" → DNS/LB resolves it → LB picks an instance
```

- **Kubernetes:** a `Service` gets a stable virtual IP and DNS name (`payment-service.default.svc`); kube-proxy/the service mesh routes to healthy pods. You rarely build discovery yourself.
- **Registries:** Consul, etcd, ZooKeeper, Eureka.
- **Service mesh** (Istio, Linkerd): a sidecar proxy runs next to every service instance and handles discovery, retries, timeouts, mTLS and metrics for outgoing calls — without code changes.

### Autoscaling

Add or remove instances automatically based on load:

```text
target: average CPU 60%
current: 10 instances at 90% CPU  → desired = ceil(10 × 90 / 60) = 15 → add 5
later:   15 instances at 30% CPU  → desired = ceil(15 × 30 / 60) = 8  → remove 7 (gradually)
```

- **Signals:** CPU (simple), requests per second per instance, queue depth (for workers), p95 latency, custom metrics.
- **Horizontal scaling** (more machines) is preferred; **vertical** (bigger machine) is simpler but has a ceiling and usually needs a restart.
- **Cooldown / stabilization windows** prevent flapping (scale up fast, scale down slowly).
- New instances take time to boot and warm up (seconds to minutes) → keep headroom, or **pre-scale** before known spikes (sale at 12:00).
- Scaling app servers doesn't help if the **database** is the bottleneck — and can make it worse (more connections).

### How servers handle concurrent requests

| Model | How | Examples | Strengths | Weaknesses |
|---|---|---|---|---|
| Process per worker | N worker processes, each handles requests | Gunicorn sync workers, PHP-FPM | Isolation, uses all cores | Memory per process; one slow request blocks a worker |
| Thread per request (pool) | Worker threads from a pool | Tomcat, Spring MVC, Django under WSGI threads | Simple blocking code | Thread count caps concurrency; memory |
| Event loop | One thread, many connections, non-blocking I/O | Node.js, asyncio/Uvicorn, Nginx | Tens of thousands of connections | Any blocking call stalls everyone; CPU work needs offloading |
| Hybrid | Processes × event loops (× thread pool) | Gunicorn/Uvicorn workers, Node.js cluster mode | Cores + many connections | Per-process state isn't shared |

**Example: Python ASGI servers (FastAPI on Uvicorn)**
- An `async def` handler runs on the event loop, so it must only `await` non-blocking I/O; a blocking call inside it (a synchronous HTTP or DB client) stalls every request on that worker.
- A plain `def` handler is run in a thread pool, so blocking libraries are fine but concurrency is capped by the pool size.
- `--workers 4` starts 4 processes, each with its own event loop, memory, caches, locks and connection pool — the same picture applies to Node.js cluster mode or Gunicorn workers.

**Sizing with Little's law:** `concurrency = throughput × latency`.
- 1,000 req/s, each holding a DB connection 20 ms → 20 connections busy on average → pool of ~30 across all workers (with headroom).
- Total DB connections = processes × pool size per process → must stay under the DB's `max_connections`.
- More threads/connections than the bottleneck can serve only adds queueing and contention.

### Load balancing at very large scale

- **Google's Maglev (NSDI 2016 paper)** replaced hardware load balancers with software running on ordinary servers. Routers spread packets across Maglev machines (ECMP), and each Maglev uses a special consistent-hashing scheme so packets of the same connection reach the same backend even as Maglev machines are added or removed. The general idea — commodity machines + consistent hashing instead of a few expensive appliances — is how large clouds build their L4 layer.
- **Power of two choices in practice:** Envoy's `LEAST_REQUEST` load balancing picks two random hosts and sends to the one with fewer active requests — the algorithm from [Algorithms](#algorithms), chosen because it needs no global state and avoids herding onto one "least loaded" server.


## CDN and edge

A **CDN (content delivery network)** is a set of servers ("edges", "points of presence") in many cities that cache your content close to users.

```text
Without CDN:   User in Chennai ──── 180 ms round trip ────► Origin in Virginia (every image, every time)

With CDN:      User in Chennai ── 10 ms ──► CDN edge in Chennai
                                              ├─ cache HIT  → returns the file immediately
                                              └─ cache MISS → fetch from origin once (180 ms),
                                                              store it, serve the next 10,000 users locally
```

**Why it matters:** lower latency (fewer long round trips, TLS handshakes close to the user), much less load and bandwidth on your origin, and it absorbs traffic spikes and DDoS attacks.

**How a request flows (pull CDN, the common kind):**

```text
1. DNS: assets.example.com → CNAME to the CDN → resolves to the nearest edge (GeoDNS / anycast)
2. Edge looks up its cache key (usually host + path + selected query params/headers)
3. HIT and still fresh (per Cache-Control max-age) → respond
4. MISS → ask the origin shield (a regional mid-tier cache) → MISS → ask origin
5. Store according to Cache-Control / s-maxage, respond
```
- **Origin shield:** without it, 200 edges missing the same file means 200 requests to your origin. With a shield, edges ask the shield and only the shield asks the origin.

**Push CDN:** you upload content to the CDN ahead of time. Useful for big, predictable files (game patches, video libraries).

**What to cache:**
- Static assets: images, JS/CSS, fonts, downloads → long TTLs (days–a year).
- Video segments (HLS/DASH) → the CDN carries almost all video traffic.
- Public API responses (product page for logged-out users, restaurant menu) → short TTLs (seconds–minutes) + ETags.
- Never: anything personalized unless the cache key includes the user (usually don't).

**Invalidation — the hard part:**
- **Versioned URLs (best):** `app.3f9a2c.js`, `/img/v7/logo.png`. New content = new URL, so you can cache the old one "forever" (`max-age=31536000, immutable`) and never purge.
- **Purge API:** "delete /menu/7 from all edges" — takes seconds to minutes to propagate; use for emergencies and for content whose URL can't change.
- **Short TTL + stale-while-revalidate** for content that changes unpredictably.

**Security at the edge:**
- **Signed URLs/cookies:** `https://cdn.example.com/video.m3u8?expires=1735689600&sig=…` — the edge checks the signature, so only paying users can fetch paid content (code in [Storage: block, file, object, data lake, warehouse](databases.md#storage-block-file-object-data-lake-warehouse)).
- **WAF + DDoS protection** run at the edge, before traffic reaches you.

**Edge compute** (Cloudflare Workers, Lambda@Edge): small functions run at the edge — redirects, A/B bucketing, auth checks, header rewrites, geo-blocking — with no round trip to origin.

**Key metric: cache hit ratio.** 95% hit ratio means the origin sees 5% of traffic; raising it to 99% cuts origin load by another 5×.

### When the edge itself breaks

On 2 July 2019, Cloudflare deployed a new WAF (web application firewall) rule containing a regular expression that backtracked catastrophically. Because the rule went to every edge server worldwide at once, CPU across the network hit 100% and Cloudflare-proxied sites returned errors for about half an hour. Cloudflare's post-incident write-up led to changes in how they test regexes and, more importantly, how they **roll out configuration**: gradually, with automatic rollback, instead of globally in one step. The broader lesson for any edge or config system: a global push is a global outage waiting to happen.
