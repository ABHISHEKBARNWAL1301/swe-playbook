# Python and DSA basics

How to approach DSA problems, complexity analysis and the pattern cheat sheet, plus the Python containers, standard-library tools and language internals you're expected to know cold. Each container section: what it maps to, the operations that matter, complexity, and the gotchas that bite. The last section covers language-level questions (GIL, generators, decorators, ...) asked outside of DSA problems.

**Code conventions:** Python 3.11+, standard library only. Problem solutions are LeetCode-style `class Solution` methods that assume LeetCode's preloaded names (`List`, `Optional`, `defaultdict`, `deque`, `heapq`, `math`, `ListNode`, `TreeNode`). Code in the core chapters is written as focused snippets and templates to adapt; code in the advanced chapters is complete, runnable as-is, and ends with assertions.


## Contents

- [How to use this book](#how-to-use-these-notes)
  - [How the notes are organised](#how-the-notes-are-organised)
  - [How to approach a problem in the interview](#how-to-approach-a-problem-in-the-interview)
  - [What gets asked, roughly how often](#what-gets-asked-roughly-how-often)
- [Complexity analysis](#complexity-analysis)
  - [Big-O in one page](#big-o-in-one-page)
  - [Reading the constraints](#reading-the-constraints)
  - [Amortized analysis](#amortized-analysis)
  - [Recursion: recurrences and the master theorem](#recursion-recurrences-and-the-master-theorem)
  - [Space complexity and Python costs](#space-complexity-and-python-costs)
- [Pattern recognition cheat sheet](#pattern-recognition-cheat-sheet)
- [List](#list)
- [Slicing](#slicing)
- [Tuple](#tuple)
- [String](#string)
- [Dictionary](#dictionary)
  - [defaultdict — auto-initializes missing keys](#defaultdict--auto-initializes-missing-keys)
  - [Why get/set is O(1)](#why-getset-is-o1)
- [Set](#set)
- [Deque](#deque)
- [Stack & Queue](#stack--queue)
- [Counter](#counter)
- [Heap (priority queue)](#heap-priority-queue)
- [Iterables toolkit](#iterables-toolkit)
  - [map / filter — transform & keep](#map--filter--transform--keep)
  - [all / any — short-circuit boolean over an iterable](#all--any--short-circuit-boolean-over-an-iterable)
- [Comprehensions](#comprehensions)
- [Lambda](#lambda)
  - [The main use: `key=`](#the-main-use-key)
  - [Also seen with map / filter](#also-seen-with-map--filter)
- [Memoization — `functools.cache` / `lru_cache`](#memoization--functoolscache--lru_cache)
- [Python Interview — Language Internals & Gotchas](#python-interview--language-internals--gotchas)
  - [`is` vs `==`](#is-vs-)
  - [Iterators vs iterables](#iterators-vs-iterables)
  - [Generators — `yield`](#generators--yield)
  - [`*args` / `**kwargs`](#args--kwargs)
  - [Decorators](#decorators)
  - [The GIL (Global Interpreter Lock)](#the-gil-global-interpreter-lock)
- [Gotchas worth memorizing](#gotchas-worth-memorizing)
  - [Pass by value or reference?](#pass-by-value-or-reference)

---

## How to use these notes


### How the notes are organised

- **This file**: how to approach a problem, complexity analysis, the pattern cheat sheet, and the Python you need.
- [linear.md](linear.md): arrays, strings, hashing, sorting, stacks, queues.
- [linkedlist-trees-tries.md](linkedlist-trees-tries.md): linked lists, trees and BSTs, tries, heaps.
- [binary-search-recursion-backtracking.md](binary-search-recursion-backtracking.md): binary search, recursion, backtracking.
- [graphs.md](graphs.md): BFS/DFS, topological sort, union-find, shortest paths, MST, SCC.
- [dp.md](dp.md): greedy and dynamic programming.
- [advanced.md](advanced.md): Bloom filters, geohash, Merkle trees, bit tricks, number theory, string matching, range queries, advanced graphs and DP, ordered sets, randomized algorithms.
- [dsa-tracker.xlsx](dsa-tracker.xlsx): 476 problems: the 140 Blind 75 + LeetCode 75 problems in these notes plus 336 more, each with topic, pattern, difficulty and file. Mark Todo/Done as you solve them; ⭐ in Revisit marks ones to come back to.

Each pattern section follows the same arc: the idea → a template → variants → problems. Problem lists only cover **Blind 75 + LeetCode 75**: each pattern shows at least one worked question, and the rest sit in a **To solve:** checklist. Every problem has a one-line statement and a LeetCode link. ✅ means it has a worked solution (my own accepted NeetCode submission, lightly cleaned, plus the idea and complexity); ⬜ means not solved yet, with a hint where one helps. ⭐ marks the ~60 most-asked problems: do those first. Each problem lives under the one pattern it teaches best; other sections link to it. Solve the problems; reading templates alone doesn't stick.

### How to approach a problem in the interview

1. **Clarify.** Input size and ranges, duplicates, negatives, empty input, sorted or not, what to return when there's no answer. The constraints often name the intended complexity (see [Reading the constraints](#reading-the-constraints)).
2. **Work an example by hand**, including an edge case. Many patterns become visible here.
3. **Say the brute force** and its complexity in one sentence. It shows you understand the problem and gives you a fallback.
4. **Find the bottleneck** — the repeated work in the brute force — and match it to a pattern: repeated range sums → prefix sums; "have I seen this?" → hash set; nested loop over a sorted array → two pointers; overlapping subproblems → DP.
5. **Code it cleanly**, narrating as you go. Name things well; small helper functions beat one long block.
6. **Test** with your example, then the edge cases (empty, one element, all equal, maximum size).
7. **State time and space complexity**, including recursion stack and output size.

### What gets asked, roughly how often

| Frequency | Topics |
|---|---|
| Almost every loop | Arrays and strings (two pointers, sliding window, prefix sums), hashing, trees (DFS/BFS), graphs (BFS/DFS, topological sort), binary search, heaps |
| Very common | Dynamic programming (1D, 2D, knapsack, strings), backtracking, linked lists, stacks (monotonic), intervals and greedy, union-find |
| Common at harder companies / OAs | Tries, Dijkstra, segment/Fenwick trees, bit manipulation, KMP and rolling hash, bitmask and digit DP |
| Rare | Max flow, suffix arrays, Manacher, heavy geometry |


## Complexity analysis


### Big-O in one page

Big-O describes how the running time (or memory) **grows** as the input grows, ignoring constant factors and smaller terms. `3n² + 10n + 7` is O(n²): for large n, the n² term dominates.

| Complexity | Name | Typical source | n = 10⁶ is… |
|---|---|---|---|
| O(1) | Constant | Hash lookup, array index | Instant |
| O(log n) | Logarithmic | Binary search, balanced tree, heap push/pop | ~20 steps |
| O(n) | Linear | One pass, two pointers, sliding window | Fast |
| O(n log n) | Linearithmic | Sorting, n heap operations | Fast |
| O(n²) | Quadratic | Nested loops over the input | Too slow (10¹² steps) |
| O(2ⁿ) | Exponential | All subsets | Only for n ≲ 20–25 |
| O(n!) | Factorial | All permutations | Only for n ≲ 10 |

- **Big-O** is an upper bound, **Big-Θ** a tight bound, **Big-Ω** a lower bound. In interviews "O" usually means the tight bound of the worst case.
- **Best, average and worst case** can differ: quicksort is O(n log n) on average, O(n²) in the worst case; hash lookups are O(1) on average, O(n) in the worst case.
- **Two inputs, two variables:** merging lists of sizes m and n is O(m + n), not O(n). A grid is O(rows × cols).

### Reading the constraints

Interview problems are sized so the intended solution runs in about a second, which in Python is roughly **10⁷ simple operations**. The input limits therefore hint at the intended complexity:

| n up to | Intended complexity | Usual techniques |
|---|---|---|
| 10–12 | O(n!), O(2ⁿ · n) | Permutations, backtracking |
| 20–25 | O(2ⁿ) | Subsets, bitmask DP, meet in the middle (for ~40) |
| 100–500 | O(n³) | Interval DP, Floyd–Warshall |
| 1,000–5,000 | O(n²) | 2D DP, pairwise comparisons |
| 10⁵–10⁶ | O(n log n) or O(n) | Sorting, heaps, binary search, two pointers, hashing |
| 10⁹ and beyond | O(log n) or O(1) | Binary search on the answer, math |

### Amortized analysis

Some operations are occasionally expensive but cheap **on average over a sequence**. A Python list over-allocates by a constant factor when full (CPython grows by ~1.125×; the textbook model doubles): an append that triggers a resize copies every element, but resizes happen so rarely that n appends cost O(n) in total — **O(1) amortized** per append.

```python
def appends_with_doubling(n: int) -> int:
    """Count element copies made by n appends into a dynamic array that doubles when full."""
    capacity, size, copies = 1, 0, 0
    for _ in range(n):
        if size == capacity:
            copies += size              # resize: copy everything into a twice-as-big array
            capacity *= 2
        size += 1
    return copies

for n in (10, 1_000, 1_000_000):
    assert appends_with_doubling(n) < 2 * n     # total work stays linear → O(1) amortized each
```

The same argument explains why the monotonic stack is O(n) despite a `while` loop inside a `for` loop: each element is pushed once and popped at most once, so the inner loop runs at most n times **in total**.

### Recursion: recurrences and the master theorem

A recursive algorithm's cost is a recurrence. Most interview recursions match one of these:

| Recurrence | Example | Complexity |
|---|---|---|
| T(n) = T(n/2) + O(1) | Binary search | O(log n) |
| T(n) = T(n−1) + O(1) | Linked-list recursion, factorial | O(n) |
| T(n) = 2T(n/2) + O(n) | Merge sort | O(n log n) |
| T(n) = 2T(n/2) + O(1) | Tree traversal | O(n) |
| T(n) = 2T(n−1) + O(1) | Naive Fibonacci, all subsets | O(2ⁿ) |
| T(n) = T(n−1) + O(n) | Selection sort, naive quicksort worst case | O(n²) |

**Master theorem** (for T(n) = a·T(n/b) + O(nᵈ)): compare d with log_b(a).
- d > log_b(a): the top level dominates → O(nᵈ).
- d = log_b(a): every level costs the same → O(nᵈ log n) (merge sort: a = 2, b = 2, d = 1).
- d < log_b(a): the leaves dominate → O(n^log_b(a)).

A quicker rule for recursion trees: **total work = (number of calls) × (work per call)**. Memoized DP is (number of distinct states) × (work per state).

### Space complexity and Python costs

- Count **auxiliary** space (extra memory you allocate) and say whether the output is included.
- **Recursion uses stack space**: a DFS on a path-shaped tree of 10⁵ nodes is O(n) space — and exceeds Python's default recursion limit of 1,000. Use an explicit stack, or `sys.setrecursionlimit` with care.
- Hidden costs in Python that interviewers notice:
  - `x in some_list` is O(n); `x in some_set` is O(1) on average.
  - Slicing `a[i:j]` copies → O(j − i). Passing slices into recursion silently adds a factor of n.
  - `s += ch` in a loop can be O(n²) overall; collect pieces in a list and `"".join` once.
  - `list.pop(0)` and `list.insert(0, x)` are O(n); use `collections.deque`.
  - Sorting is O(n log n) even when you only need the minimum — use `min()` or a heap.

The [Python interview reference](python.md) lists the cost of every built-in container operation.


## Pattern recognition cheat sheet

Read the problem, spot the signal, reach for the technique. When two rows match, the constraints ([Reading the constraints](#reading-the-constraints)) usually decide.

| Signal in the problem | Technique | Where |
|---|---|---|
| Sorted array; pair or triple with a target sum | Two pointers | [Pattern 2: Two Pointers](linear.md#pattern-2-two-pointers) |
| Longest/shortest subarray or substring with a condition | Sliding window | [Pattern 3: Sliding Window](linear.md#pattern-3-sliding-window) |
| Many range-sum queries; "subarray sum equals k" | Prefix sums (+ hash map of counts) | [Pattern 1: Prefix Sums](linear.md#pattern-1-prefix-sums) |
| Range queries **with updates** | Fenwick tree / segment tree | [Range queries: Fenwick tree, segment tree, sparse table](advanced.md#range-queries-fenwick-tree-segment-tree-sparse-table) |
| "Have I seen this?", counts, grouping by a key | Hash map / set | [Hashing](linear.md#hashing) |
| Sorted input, or "minimum value such that…" monotonic answer | Binary search (on the answer) | [Binary search](binary-search-recursion-backtracking.md#binary-search) |
| Next greater/smaller element; histogram areas | Monotonic stack | [Monotonic Stack — Next Greater / Smaller](linear.md#monotonic-stack--next-greater--smaller) |
| Sliding window max/min | Monotonic deque | [Monotonic Deque — Sliding Window Max/Min](linear.md#monotonic-deque--sliding-window-maxmin) |
| k largest/smallest, merge k sorted, running median | Heap | [Heaps](linkedlist-trees-tries.md#heaps) |
| All subsets / permutations / combinations; n ≤ 20 | Backtracking | [Recursion and backtracking](binary-search-recursion-backtracking.md#recursion-and-backtracking) |
| Tree depth, paths, subtree properties | DFS (recursion), tree DP | [Trees and BSTs](linkedlist-trees-tries.md#trees-and-bsts) |
| Level order, shortest path in an unweighted graph or grid | BFS | [Graphs](graphs.md#graphs-1) |
| Dependencies, ordering, "can all courses be finished?" | Topological sort | [Topological Sorting](graphs.md#topological-sorting) |
| Connected groups, merging sets, cycle in an undirected graph | Union-find | [Disjoint Set Union (DSU) / Union-Find](graphs.md#disjoint-set-union-dsu--union-find) |
| Weighted shortest path | Dijkstra (0-1 BFS if weights are 0/1) | [Shortest Path Algorithms](graphs.md#shortest-path-algorithms), [0-1 BFS](advanced.md#0-1-bfs) |
| Prefix matching, autocomplete, word search on a board | Trie | [Trie](linkedlist-trees-tries.md#trie) |
| Intervals: merge, schedule, minimum rooms | Sort + sweep or greedy | [Pattern 1: Interval Scheduling](dp.md#pattern-1-interval-scheduling) |
| "Number of ways", "min/max cost", overlapping subproblems | Dynamic programming | [Dynamic programming](dp.md#dynamic-programming) |
| Count integers ≤ N with a digit property | Digit DP | [Digit DP](advanced.md#digit-dp) |
| n ≤ 20 with a "visited set" in the state | Bitmask DP | [Bitmask & Probability DP](dp.md#bitmask--probability-dp) |
| n ≈ 40, subset sums | Meet in the middle | [Meet in the middle](advanced.md#meet-in-the-middle) |
| Pattern occurrence in a text, repeated prefixes | KMP / Z-function / rolling hash | [String matching: KMP, Z-function, Manacher](advanced.md#string-matching-kmp-z-function-manacher) |
| Pairs that cancel, single unpaired value, subsets as integers | Bit manipulation | [Bit manipulation](advanced.md#bit-manipulation) |
| Answer "modulo 10⁹ + 7", counting arrangements | Modular arithmetic, nCr | [Modular arithmetic and counting](advanced.md#modular-arithmetic-and-counting) |
| Floor/ceiling with inserts and deletes | Ordered set (or bisect) | [Ordered sets, balanced BSTs and skip lists](advanced.md#ordered-sets-balanced-bsts-and-skip-lists) |
| Random sample from a stream; uniform shuffle | Reservoir sampling, Fisher–Yates | [Randomized and streaming algorithms](advanced.md#randomized-and-streaming-algorithms) |
| Linked list cycle or middle | Fast and slow pointers | [Linked lists](linkedlist-trees-tries.md#linked-lists) |


---

## List

Dynamic array (`std::vector`). Contiguous, indexable, mutable.

```python
nums = []            # list()
nums = [1, 2, 3]
nums = [0] * n       # n zeros
grid = [[0] * c for _ in range(r)]   # r×c — see GOTCHA below
```

| Operation     | Code                | Complexity     |
| ------------- | ------------------- | -------------- |
| Append        | `nums.append(x)`    | O(1) amortized |
| Pop last      | `nums.pop()`        | O(1)           |
| Insert        | `nums.insert(i, x)` | O(n)           |
| Pop index     | `nums.pop(i)`       | O(n)           |
| Remove value  | `nums.remove(x)`    | O(n)           |
| Membership    | `x in nums`         | O(n)           |
| Index of      | `nums.index(x)`     | O(n)           |
| Count         | `nums.count(x)`     | O(n)           |
| Extend        | `nums.extend(lst)`  | O(k)           |
| Sort          | `nums.sort()`       | O(n log n)     |
| Reverse       | `nums.reverse()`    | O(n)           |
| Min/Max/Sum   | `min/max/sum(nums)` | O(n)           |
| Length        | `len(nums)`         | O(1)           |

```python
nums.sort()                       # in place, stable
nums.sort(key=lambda x: -x)       # by key
nums.sort(reverse=True)
b = sorted(nums)                  # returns new list, leaves nums alone
```

> **GOTCHA — `*` aliases references.** `[[0]*3]*3` makes **three references to the same inner list**; writing `grid[0][0]=1` changes every row. Always build 2D with a comprehension: `[[0]*3 for _ in range(3)]`.

---

## Slicing

`a[start:stop:step]` — `stop` exclusive. Always returns a **new** list (copy).

```python
a[2:5]      # indices 2,3,4
a[:k]       # first k
a[-k:]      # last k
a[::-1]     # reversed copy
a[::2]      # every other
a[:]        # shallow copy of whole list
a[i:i] = [x, y]   # insert without removing
del a[i:j]        # delete a range
```

Out-of-range slices are safe (clamped); out-of-range **index** raises `IndexError`.

---

## Tuple

Immutable list. Hashable (if its elements are) → usable as `dict` keys and `set` members.

```python
t = (1, 2, 3)
t = 1, 2, 3          # parens optional
x, y = y, x          # swap via tuple packing
for i, v in enumerate(nums): ...   # tuples everywhere
```

Use for fixed records, multiple return values, and composite keys: `seen.add((r, c))`.

---

## String

Immutable sequence of chars. Every "mutation" builds a new string.

```python
s = "hello"
s[0], s[-1], s[1:4]          # index / slice like a list
"h",   "o",   "ell"
```

| Method            | Returns                          |
| ----------------- | -------------------------------- |
| `s.split()` / `s.split(sep)` | list — no arg: split on runs of whitespace, drop empties; with `sep`: split on each exact `sep`, keeping empty strings |
| `" ".join(lst)`   | string from iterable of strings  |
| `s.strip()`       | trim both ends (`lstrip/rstrip`) |
| `s.lower/upper()` | case-folded copy                 |
| `s.replace(a, b)` | all occurrences                  |
| `s.find(x)`       | index or `-1`                    |
| `s.startswith/endswith(x)` | bool                    |
| `s.isdigit/isalpha/isalnum()` | bool                 |
| `ord(c)` / `chr(n)` | char ↔ codepoint               |


```python
ord('a')                 # 97  — for bucket indexing
chr(97)                  # 'a'
```

> **GOTCHA — `s += c` in a loop can be O(n²).** Each concat may copy the whole string. CPython often resizes in place, but that's an implementation detail (not in PyPy, not when the string is aliased). Append to a `list` and `"".join(parts)` once → guaranteed O(n).

---

## Dictionary

Hash map (`unordered_map`). O(1) average ops. Insertion-ordered since 3.7.

```python
d = {}                   # dict()
d = {"a": 1, "b": 2}
```

| Operation     | Code                | Complexity |
| ------------- | ------------------- | ---------- |
| Get / set     | `d[k]` / `d[k]=v`   | O(1)       |
| Safe get      | `d.get(k, default)` | O(1)       |
| Set-if-absent | `d.setdefault(k, default)` | O(1) |
| Delete        | `del d[k]`          | O(1)       |
| Pop           | `d.pop(k, default)` | O(1)       |
| Membership    | `k in d`            | O(1)       |

```python
for k, v in d.items(): ...
for k in d: ...              # iterates keys
d[k] = d.get(k, 0) + 1       # frequency count (or use Counter)
```

> **GOTCHA — `d[k]` on a missing key raises `KeyError`.** Use `.get(k, default)`, `defaultdict`, or `in` first.

### defaultdict — auto-initializes missing keys

```python
from collections import defaultdict

freq  = defaultdict(int)     # freq[x] += 1   (missing → 0)
adj   = defaultdict(list)    # graph: adj[u].append(v)
```

Accessing a missing key **creates** it. To avoid silently growing the dict, read with `.get` instead of `[]`.

### Why get/set is O(1)

A dict is backed by a **hash table**: a flat array of slots. To store `d[k] = v`:

```
1. h = hash(k)             # k → big integer  (O(1) for ints; O(len) for str, then cached; O(size) for tuples, not cached)
2. i = h % capacity        # fold into a slot index
3. store (k, v) at slot i
```

Lookup repeats the same arithmetic to jump straight to slot `i` — no scan. That's the O(1): a hash + a mod + one array access, independent of how many keys exist.

#### Wait — doesn't "jumping to slot `i`" itself take time?

No, and this is the load-bearing fact behind every hash-table claim. An array is a **contiguous block of memory** of fixed-size slots. The address of slot `i` is computed directly:

```
addr(i) = base_address + i * slot_size
```

That's one multiplication and one addition — constant time, **independent of `i` or of `n`**. The CPU then reads the value at that address in one memory operation. There's no "walk to position `i`" step.

```
slot:        0      1      2      3      4      5
memory:   [ ... ][ ... ][ ... ][ ... ][ ... ][ ... ]
          ▲                    ▲
          base                 base + 3 * slot_size   ← jump straight here
```

Contrast with a **linked list**: nodes are scattered in memory, so reaching node `i` means following `i` pointers — O(i). That's why `list[i]` in Python (array-backed) is O(1) but walking a `ListNode` chain to index `i` is O(n).

> **Asymptotically O(1), not "literally free."** A real read still pays for cache misses, page faults, and (for disk-backed hash tables / DB indexes) actual disk seeks. But none of those scale with `n` — they're constants the Big-O hides.

The catch: two different keys can land on the same slot (`h1 % cap == h2 % cap`). That's a **collision**, and how you resolve it defines the table.

#### Chaining

Each slot holds a **bucket** (a small list/linked list) of all entries that hashed there. Insert appends to the bucket; lookup hashes to the slot, then scans that one short bucket comparing keys.

```
slot 0 → (k1,v1)
slot 1 → (k4,v4) → (k7,v7)      ← two keys collided here
slot 2 →
slot 3 → (k2,v2)
```

#### Open addressing (what CPython uses)

No buckets — every entry lives **inline** in the slot array. On collision, **probe** for the next free slot by a fixed rule (linear: `i+1, i+2…`; CPython uses a pseudo-random sequence derived from the full hash). Lookup probes the same sequence until it finds the key or an empty slot.

```
insert k4 → slot 1 taken → probe → slot 2 free → place k4 there
```

#### Why it stays O(1) on average

Both schemes degrade to **O(n)** if everything collides into one chain/cluster. They stay O(1) by keeping the **load factor** (entries ÷ capacity) low — CPython resizes (≈ doubles, rehashing all keys) once the table is ~2/3 full, so buckets/probe-runs stay short.

| Strategy        | Collision goes to            | Used by                     |
| --------------- | ---------------------------- | --------------------------- |
| Chaining        | a list at the same slot      | Java `HashMap`, C++ `unordered_map` |
| Open addressing | the next probed slot, inline | **CPython** `dict` / `set`  |

> **GOTCHA — keys must be hashable & immutable.** Hashing a `list` raises `TypeError`. And if a key's hash changed after insertion, lookup would probe the wrong slot — which is exactly why mutable types are barred as keys.

---

## Set

Hash set (`unordered_set`). O(1) membership. Elements must be hashable (no lists/dicts; tuples OK).

```python
s = set()                # {} is an empty DICT, not a set
s = {1, 2, 3}
seen = set(nums)         # dedup + fast lookup
```

| Operation  | Code           | Complexity                  |
| ---------- | -------------- | --------------------------- |
| Add        | `s.add(x)`     | O(1)                        |
| Discard    | `s.discard(x)` | O(1) — no error if absent   |
| Remove     | `s.remove(x)`  | O(1) — `KeyError` if absent |
| Membership | `x in s`       | O(1)                        |

```python
a | b    # union          a & b    # intersection
a - b    # difference     a ^ b    # symmetric difference
a <= b   # subset
frozenset(x)   # immutable, hashable set — usable as dict key
```

A `set` is conceptually a `dict` with keys but no values — also an open-addressing hash table (its own implementation in CPython: no insertion order, slightly different probing) (see [Why get/set is O(1)](#why-getset-is-o1) above). So `x in s` is the O(1) slot lookup, and membership in a list (`x in lst`, O(n)) is the trap it replaces.

---

## Deque

Double-ended queue (`collections.deque`). O(1) push/pop at **both** ends — the list's `pop(0)`/`insert(0, x)` are O(n), so use deque for queues.

```python
from collections import deque
dq = deque()             # deque(iterable), deque(maxlen=k)
```

| Operation    | Code               | Complexity |
| ------------ | ------------------ | ---------- |
| Push right   | `dq.append(x)`     | O(1)       |
| Push left    | `dq.appendleft(x)` | O(1)       |
| Pop right    | `dq.pop()`         | O(1)       |
| Pop left     | `dq.popleft()`     | O(1)       |
| Rotate       | `dq.rotate(k)`     | O(k)       |
| Peek         | `dq[0]` / `dq[-1]` | O(1)       |

Used in: **BFS**, **sliding-window maximum** (monotonic queue), bounded history (`maxlen`).

---

## Stack & Queue

**Stack (LIFO)** — just a list:

```python
st = []
st.append(x)      # push
st.pop()          # pop top   — both O(1)
st[-1]            # peek
while st: ...     # empty check
```

**Queue (FIFO)** — use a deque, never `list.pop(0)`:

```python
q = deque()
q.append(x)       # enqueue
q.popleft()       # dequeue   — both O(1)
```

---

## Counter

Frequency map built on `dict`. Missing keys read as `0` (no `KeyError`).

```python
from collections import Counter
cnt = Counter("aabbbc")      # {'b':3,'a':2,'c':1}
cnt = Counter(nums)
```

```python
cnt[x]                  # count (0 if absent)
cnt.most_common(k)      # top-k as [(val, count), ...]
cnt.most_common()[-1]   # least common
list(cnt.elements())    # expand back to elements
```

```python
c1 + c2    # add counts (drops <= 0 results)
c1 - c2    # subtract, keep only > 0
c1 & c2    # min of each shared key (multiset intersection)
c1 | c2    # max of each (multiset union)
```

Anagram check in one line: `Counter(s) == Counter(t)`.

---

## Heap (priority queue)

`heapq` — a **min-heap** over a plain list. `heap[0]` is the smallest.

```python
import heapq
h = []
heapq.heappush(h, x)    # O(log n)
heapq.heappop(h)        # smallest — O(log n)
h[0]                    # peek min — O(1)
heapq.heapify(nums)     # list → heap in place, O(n)
```

| Helper                        | Use                     |
| ----------------------------- | ----------------------- |
| `heapq.heappushpop(h, x)`     | push then pop (cheaper) |
| `heapq.nlargest(k, it)`       | top-k                   |
| `heapq.nsmallest(k, it)`      | bottom-k                |

```python
heapq.heappush(h, -x); -heapq.heappop(h)     # MAX-heap: negate
heapq.heappush(h, (priority, item))          # order by tuple
```


> **Top-k pattern:** keep a min-heap of size `k`; push, and `heappop` when `len > k`. The k largest survive in O(n log k).

---

## Iterables toolkit

Work on any iterable — used constantly:

```python
len, sum, min, max, abs, round
sorted(it, key=..., reverse=...)   # new list
reversed(seq)                      # iterator
enumerate(it, start=0)             # (index, value)
zip(a, b)                          # pair up; stops at shortest
map(fn, it)  /  filter(fn, it)     # lazy iterators
all(it)  /  any(it)                # bool over iterable
```

```python
for i, v in enumerate(nums): ...
for a, b in zip(arr1, arr2): ...
total = sum(x*x for x in nums)          # generator — no temp list
mx = max(words, key=len)                # arg-max by key
a, b = zip(*pairs)                       # unzip
```

> `min`/`max` raise on empty input — pass `default=`: `max(nums, default=0)`.

### map / filter — transform & keep

Both return **lazy iterators** — wrap in `list()` to materialize. In practice a comprehension is more readable; reach for these when piping into another consumer.

```python
squares = map(lambda x: x*x, nums)       # lazy; iterate or list() it
evens = filter(lambda x: x % 2 == 0, nums)
nonempty = filter(None, items)           # filter(None, ...) drops falsy values
```

### all / any — short-circuit boolean over an iterable

`all` → True if every element is truthy (vacuously True on empty). `any` → True if at least one is. Both **stop early** at the first decisive element.

```python
all(x > 0 for x in nums)                 # all positive?
any(x < 0 for x in nums)                 # any negative?
all(grid[r][c] == 0 for r in range(R))   # column all zero?
if any(word in s for word in banned): ...
```

> Pass a **generator** (no brackets), not a list comp — `any(x < 0 for x in huge)` bails on the first hit instead of building the whole list.

---

## Comprehensions

Faster and clearer than manual loops; the Pythonic default.

```python
[x*x for x in nums]                       # list
[x for x in nums if x > 0]                # filter
[x if x > 0 else 0 for x in nums]         # transform
{x for x in nums}                         # set
{k: v for k, v in pairs}                  # dict
[(r, c) for r in range(R) for c in range(C)]   # nested
```

---

## Lambda

A `lambda` is an **anonymous function** of one expression — no `def`, no name, no `return` (the expression's value is returned). These two are equivalent:

```python
f = lambda x: x * 2          # f(3) → 6
def f(x): return x * 2       # same thing
```

Syntax: `lambda <args>: <single expression>`. It can take any args (`lambda x, y: x + y`, `lambda: 0`) but the body must be **one expression** — no statements, loops, or assignments.

### The main use: `key=`

A `key` function maps each element to the value you want to **sort/compare by**. `lambda` lets you write that inline instead of defining a throwaway named function.

```python
nums.sort(key=lambda x: abs(x))              # order by magnitude: [0,-1,2,-3]
max(items, key=lambda it: it.score)          # element with the largest .score
min(points, key=lambda p: p[0]**2 + p[1]**2) # point closest to origin
sorted(words, key=len)                       # by length (len is already a fn — no lambda needed)
```

**Tuple key = multi-level sort.** Python compares tuples left-to-right, so return a tuple to sort by several fields. Negate a numeric field to flip that field's direction:

```python
sorted(pairs, key=lambda p: (p[1], -p[0]))   # by p[1] ascending, ties broken by p[0] descending
sorted(people, key=lambda x: (x.age, x.name))# age asc, then name A→Z
```

Same `key=` works in `sorted`, `list.sort`, `min`, `max`, `heapq.nlargest/nsmallest`.

### Also seen with map / filter

```python
list(map(lambda x: x*x, nums))               # but a comprehension is clearer: [x*x for x in nums]
list(filter(lambda x: x % 2 == 0, nums))
```

> **When NOT to use it.** If the logic spans multiple lines, is reused, or needs a name to be readable, write a real `def`. A lambda assigned to a variable (`f = lambda x: ...`) is just a worse `def` — use `def`.

---

## Memoization — `functools.cache` / `lru_cache`

Wrap a pure function so repeated calls with the same args return a cached result instead of recomputing. This is the one-line way to turn an exponential recursion into a polynomial one (top-down DP).

```python
from functools import cache, lru_cache

@cache                      # unbounded cache (Python 3.9+)
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)

@lru_cache(maxsize=None)    # same as @cache; maxsize=N keeps only the N most-recent
def f(args): ...
```

- Arguments must be **hashable** (ints, strings, tuples — not lists or dicts). Convert a list to a `tuple` before passing it in.
- `@cache` is unbounded; `@lru_cache(maxsize=N)` evicts least-recently-used entries once it exceeds `N`.
- Only for **pure** functions (same input → same output, no side effects). Caching something that reads mutable state or the clock gives stale results.
- Inspect/clear with `fib.cache_info()` and `fib.cache_clear()`.

```python
def solve(grid):
    R, C = len(grid), len(grid[0])

    @cache
    def dp(r, c):                       # memoize on the (r, c) state
        if r == R - 1 and c == C - 1:
            return grid[r][c]
        best = float('inf')
        if r + 1 < R: best = min(best, dp(r + 1, c))
        if c + 1 < C: best = min(best, dp(r, c + 1))
        return grid[r][c] + best

    return dp(0, 0)
```

---

## Python Interview — Language Internals & Gotchas

Questions interviewers probe beyond DSA problems — how the language itself works.

### `is` vs `==`

`==` compares **values** (calls `__eq__`); `is` compares **identity** (same object in memory).

```python
a = [1, 2]
b = [1, 2]
a == b        # True  — same value
a is b        # False — different objects
a is a        # True

# small ints (-5..256) and short strings are cached/interned — `is` can look True by accident
x = 256; y = 256
x is y        # True  (cached)
x = 257
y = 257       # typed on separate REPL lines
x is y        # False (usually); in one script or one line it can be True — never rely on this
```

> Use `is` only for `None` / `True` / `False` singleton checks (`if x is None`). Use `==` for everything else.

### Iterators vs iterables

An **iterable** has `__iter__` (can hand out an iterator: `list`, `dict`, `str`, ...). An **iterator** has `__next__` (produces values one at a time, remembers position, raises `StopIteration` when done). Every iterator is an iterable; not every iterable is an iterator.

```python
it = iter([1, 2, 3])    # list (iterable) → iterator
next(it)                 # 1
next(it)                 # 2
for x in [1, 2, 3]: ...  # `for` calls iter() then next() under the hood
```

### Generators — `yield`

A function with `yield` returns a **generator** (an iterator) instead of running to completion. Each `next()` call resumes right after the last `yield` — state is preserved between calls without storing the whole sequence.

```python
def count_up_to(n):
    i = 1
    while i <= n:
        yield i
        i += 1

for x in count_up_to(3): print(x)   # 1 2 3, one at a time
```

- **Lazy** — values are produced on demand, so `count_up_to(10**9)` runs in O(1) memory, not O(n).
- A **generator expression** `(x*x for x in nums)` is the lazy counterpart of a list comprehension — same syntax minus the brackets, one value at a time instead of the whole list built up front. Reach for it when you'll iterate once and don't need a list (e.g. piping straight into `sum`/`any`/`all` — see [Iterables toolkit](#iterables-toolkit)).
- Once exhausted, a generator can't be restarted — call the function again for a fresh one.

### `*args` / `**kwargs`

Collect a variable number of positional / keyword arguments into a `tuple` / `dict`.

```python
def f(*args, **kwargs):
    print(args)       # tuple of positional args
    print(kwargs)      # dict of keyword args

f(1, 2, a=3, b=4)      # args=(1, 2), kwargs={'a': 3, 'b': 4}
```

The same `*` / `**` **unpack** at a call site — the reverse direction:

```python
nums = [1, 2, 3]
print(*nums)           # unpacks: print(1, 2, 3)
d = {'a': 1, 'b': 2}
f(**d)                 # unpacks: f(a=1, b=2)
```

### Decorators

A decorator wraps a function to add behavior without changing its code. `@dec` above `def f` is sugar for `f = dec(f)`.

```python
def timer(fn):
    def wrapper(*args, **kwargs):
        import time
        start = time.time()
        result = fn(*args, **kwargs)
        print(f"{fn.__name__} took {time.time()-start:.4f}s")
        return result
    return wrapper

@timer
def slow(): ...
```

`@cache` / `@lru_cache` ([Memoization](#memoization--functoolscache--lru_cache) above) are the decorators you'll actually reach for in interviews.

### The GIL (Global Interpreter Lock)

CPython's GIL lets only **one thread execute Python bytecode at a time**, even on a multi-core machine.

> Since 3.13 there's an optional **free-threaded build** (`python3.13t` / `python3.14t`, PEP 703 and PEP 779) with no GIL, where `threading` does give CPU parallelism. The default build still has the GIL.

| Workload  | Use                       | Why                                                    |
| --------- | -------------------------- | ------------------------------------------------------- |
| I/O-bound | `threading` / `asyncio`   | a thread releases the GIL while waiting on network/disk |
| CPU-bound | `multiprocessing`         | separate processes → separate GILs → true parallelism   |

`threading` alone does **not** speed up CPU-bound work — every thread still fights over the one GIL.

---

## Gotchas worth memorizing

```python
# Integer vs float division
7 // 2      # 3   floor (note: -7 // 2 == -4, floors toward -∞)
7 / 2       # 3.5 always float
7 % 3       # 1   ; -7 % 3 == 2 (result takes sign of divisor)
divmod(7, 3)        # (2, 1)

# Truthiness — empty containers are falsy
if not nums: ...            # empty list/str/dict/set, 0, None

# Chained comparison
if 0 <= i < n: ...

# Swap, no temp
a, b = b, a

# Unbounded ints — no overflow
2 ** 100

# float infinity for init
best = float('inf'); worst = float('-inf')
```

### Pass by value or reference?

Neither, exactly — Python passes **the reference, by value** (often called *call by object reference* or *call by sharing*). Every variable is a **name** pointing at an object; assignment binds a name to an object, it never copies the object. When you call `f(x)`, the parameter becomes a *second name* for the very same object `x` points to.

What the function can do then depends entirely on whether that object is **mutable**:

```python
# Immutable (int, str, tuple, float, bool) — rebinding inside doesn't escape
def bump(n):
    n += 1          # rebinds local name to a NEW int; caller's x untouched
    return n
x = 5
bump(x)             # → 6, but
x                   # still 5

# Mutable (list, dict, set) — mutating the object IS visible to the caller
def push(lst):
    lst.append(99)  # mutates the SAME object both names point to
arr = [1, 2]
push(arr)
arr                 # [1, 2, 99]   ← changed!
```

The dividing line is **mutate vs rebind**, not the type:

```python
def f(lst):
    lst.append(1)   # mutates caller's object        → visible outside
    lst = [0, 0]    # rebinds the LOCAL name only     → caller unaffected
```

After `lst = [0, 0]`, the parameter name points at a brand-new list; the caller's variable still points at the original. So even with a mutable argument, **reassigning the parameter** never reaches the caller — only in-place mutation does.

> **To protect a caller's list, copy at the boundary:** `def f(lst): lst = lst[:]` (shallow) or `copy.deepcopy(lst)` for nested data.

> **GOTCHA — mutable default argument.** A default value is evaluated **once**, when the function is defined — not per call. So `def f(acc=[])` creates a single list that every call without an argument shares and keeps mutating. Use the `None` sentinel:
> ```python
> def f(acc=None):
>     if acc is None:
>         acc = []        # fresh list each call
> ```

> **GOTCHA — copy semantics.** `b = a` aliases; `b = a[:]` / `a.copy()` is a **shallow** copy (nested objects still shared). For nested structures use `copy.deepcopy(a)`.
