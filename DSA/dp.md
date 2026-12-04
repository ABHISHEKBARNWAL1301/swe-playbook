# Greedy and dynamic programming

Greedy, then dynamic programming (linear, LIS, knapsack, string, state machine, interval, game, grid, tree, bitmask).

## Contents

- [Greedy](#greedy)
  - [How to recognize a greedy problem](#how-to-recognize-a-greedy-problem)
  - [Pattern 1: Interval Scheduling](#pattern-1-interval-scheduling)
  - [Pattern 2: Sweep Line Algorithm](#pattern-2-sweep-line-algorithm)
  - [Pattern 3: Jump Game](#pattern-3-jump-game)
  - [Pattern 4: Sorted + Two Pointers](#pattern-4-sorted--two-pointers)
  - [Pattern 5: Greedy + Heap](#pattern-5-greedy--heap)
  - [Quick reference](#quick-reference)
- [Dynamic programming](#dynamic-programming)
  - [Top-down (Memoization)](#top-down-memoization)
  - [Bottom-up (Tabulation)](#bottom-up-tabulation)
  - [DP vs Greedy: When to Use Which?](#dp-vs-greedy-when-to-use-which)
  - [Pattern 1: Linear DP (1D)](#pattern-1-linear-dp-1d)
  - [Pattern 2: Longest Increasing Subsequence (LIS)](#pattern-2-longest-increasing-subsequence-lis)
  - [Pattern 3: Knapsack (0/1, Unbounded, Bounded)](#pattern-3-knapsack-01-unbounded-bounded)
  - [Pattern 4: String DP](#pattern-4-string-dp)
  - [Pattern 5: State Machine DP](#pattern-5-state-machine-dp)
  - [Pattern 6: Interval DP](#pattern-6-interval-dp)
  - [Pattern 7: Game Theory DP (Minimax)](#pattern-7-game-theory-dp-minimax)
  - [Pattern 8: Grid DP](#pattern-8-grid-dp)
  - [Pattern 9: Tree DP](#pattern-9-tree-dp)
  - [Bitmask & Probability DP](#bitmask--probability-dp)

---

## Greedy

Make the locally optimal choice at every step. Works when the problem has the **greedy choice property** — local optimum leads to global optimum — and **optimal substructure**.

Greedy is NOT always correct. If you can construct a counterexample where greedy fails, you need DP. See the robber example in [DP vs Greedy](#dp-vs-greedy-when-to-use-which).

### How to recognize a greedy problem

- "Maximum / minimum number of …"
- "Earliest / latest …"
- Sort + scan solves it
- Interchange argument: swapping two adjacent choices never improves the answer

### Pattern 1: Interval Scheduling

Sort intervals by start or end time, then scan sequentially to select, merge, or insert intervals.

#### Activity Selection — max non-overlapping intervals

Sort by **end time**. Greedily pick each interval whose start is `≥` the last selected end.

```python
def max_non_overlap(intervals):
    intervals.sort(key=lambda x: x[1])
    count = 0
    last_end = float('-inf')
    for s, e in intervals:
        if s >= last_end:
            count += 1
            last_end = e
    return count
```

**Why end time?** Picking the interval that ends earliest leaves the most room for the rest. Minimum intervals to remove = `n - max_non_overlap`.

#### Merge overlapping intervals

Sort by **start time**. Scan and merge.

```python
def merge(intervals):
    intervals.sort()
    out = [intervals[0]]
    for s, e in intervals[1:]:
        if s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
```

#### Insert interval

Insert a new interval into sorted non-overlapping intervals and merge if necessary.

```python
def insert(intervals, newInterval):
    out = []
    i, n = 0, len(intervals)
    # Add all intervals ending before newInterval starts
    while i < n and intervals[i][1] < newInterval[0]:
        out.append(intervals[i])
        i += 1
    # Merge overlapping intervals with newInterval
    while i < n and intervals[i][0] <= newInterval[1]:
        newInterval[0] = min(newInterval[0], intervals[i][0])
        newInterval[1] = max(newInterval[1], intervals[i][1])
        i += 1
    out.append(newInterval)
    # Add remaining intervals
    while i < n:
        out.append(intervals[i])
        i += 1
    return out
```

#### Problems

##### ✅ Meeting Rooms

Can one person attend every meeting? · [LeetCode](https://leetcode.com/problems/meeting-rooms/)

```python
class Solution:
    def canAttendMeetings(self, intervals: List[Interval]) -> bool:
        intervals.sort(key=lambda i: i.start)

        for i in range(1, len(intervals)):
            i1 = intervals[i - 1]
            i2 = intervals[i]

            if i1.end > i2.start:
                return False
        return True
```

**Idea:** Sort by start; any meeting that starts before the previous one ends is a clash. O(n log n).

##### ✅ ⭐ Merge Intervals

Merge all overlapping intervals. · [LeetCode](https://leetcode.com/problems/merge-intervals/)

```python
class Solution:
    def merge(self, intervals: List[List[int]]) -> List[List[int]]:
        intervals.sort()
        ans = [intervals[0]]

        for i in range(1, len(intervals)):
            if ans[-1][1] >= intervals[i][0]:
                ans[-1][1] = max(ans[-1][1], intervals[i][1])
            else:
                ans.append(intervals[i])

        return ans
```

**Idea:** Sort by start. If the next interval starts before the last merged one ends, stretch the end; otherwise start a new interval. O(n log n).

##### ✅ Non-overlapping Intervals

Fewest intervals to remove so none overlap. · [LeetCode](https://leetcode.com/problems/non-overlapping-intervals/)

```python
class Solution:
    def eraseOverlapIntervals(self, intervals: List[List[int]]) -> int:
        intervals.sort( key = lambda x : x[1])
        numNonOverlapInterval = 0
        lastEnd = float(-math.inf)

        for s, e in intervals:
            if s >= lastEnd:
                numNonOverlapInterval += 1
                lastEnd = e

        return len(intervals) - numNonOverlapInterval
```

**Idea:** Activity selection: sort by end and keep every interval that starts after the last kept end. Removals = total − kept. Ending earliest leaves the most room. O(n log n).

**To solve:**

- ⬜ [Insert Interval](https://leetcode.com/problems/insert-interval/) — copy the ones before, merge the overlapping ones, copy the rest
- ⬜ [Minimum Number of Arrows to Burst Balloons](https://leetcode.com/problems/minimum-number-of-arrows-to-burst-balloons/) — sort by end, shoot at the end

### Pattern 2: Sweep Line Algorithm

#### Basic Knowledge & Core Concept

The **Sweep Line (or Line Sweep)** algorithm conceptualizes a 1D line (or 2D vertical line) sweeping across coordinates/timestamps from left to right (`-∞` to `+∞`).

Instead of comparing every object against every other object ($O(N^2)$), Sweep Line transforms the problem into event-driven processing ($O(N \log N)$):

1. **Decompose into Events**: Break range/interval objects into discrete point events — e.g., an interval `[start, end]` becomes a "Start Event" at `start` and an "End Event" at `end`.
2. **Sort Events**: Sort all events by timestamp/coordinate.
3. **Maintain Active State**: Iterate through sorted events and update a dynamic state (e.g., running total counter, max-heap of active heights, or balanced BST of active segments).

> **Tie-breaking Rule:** When two events occur at the exact same coordinate (e.g., end event of interval A and start event of interval B), event ordering depends on interval boundary rules:
> - **Inclusive intervals `[start, end]`**: process **Start before End** (overlapping at boundaries count as concurrent).
> - **Exclusive intervals `(start, end)`**: process **End before Start** (releasing resources before allocating new ones).

---

#### Key Use Cases

##### 1D Concurrency & Max Overlapping (Difference Array / Point Events)

**Use case:** Finding maximum concurrent items at any point in time, checking total capacity, or calculating overlap metrics across continuous ranges.

**Approach:** Turn each interval `(s, e, val)` into `(s, +val)` and `(e, -val)`. Sort by time and accumulate `current_capacity`.

```python
def car_pooling(trips, capacity):
    events = []
    for n, s, e in trips:
        events.append((s, n))    # Pick up passengers
        events.append((e, -n))   # Drop off passengers
    
    # Sort events by time; if times equal, drop-offs (-n) come before pick-ups (+n)
    events.sort(key=lambda x: (x[0], x[1]))
    
    cur = 0
    for _, delta in events:
        cur += delta
        if cur > capacity:
            return False
    return True
```

##### Two-Pointer Sweep (Separated Start/End Arrays)

**Use case:** When you only care about overlap counts (like room allocation) and don't need custom event payloads or multi-attribute state.

**Approach:** Extract and sort `starts` and `ends` independently. Use two pointers to simulate the sweep line advancing.

```python
def min_meeting_rooms(intervals):
    starts = sorted(s for s, _ in intervals)
    ends   = sorted(e for _, e in intervals)
    rooms = used = i = j = 0
    while i < len(starts):
        if starts[i] < ends[j]:  # Meeting starts before earliest ending meeting
            used += 1; i += 1
        else:                     # A room frees up
            used -= 1; j += 1
        rooms = max(rooms, used)
    return rooms
```

##### 2D Sweep Line with Dynamic Active Set (Sweep Line + Heap / Sorted Set)

**Use case:** Geometrical sweep line problems where active elements have varying properties (e.g., building heights, overlapping rectangles, skyline contour).

**Approach:** Sweep along X-axis. As the sweep line crosses X, maintain active entities along Y-axis in a Heap or Balanced BST.

```python
import heapq

def get_skyline(buildings):
    # Events: (x, -height, right) for start, (x, 0, 0) for end
    # Using -height so starts process taller buildings first
    events = []
    for l, r, h in buildings:
        events.append((l, -h, r))  # Start of building
        events.append((r, 0, 0))   # End marker
    events.sort()

    res = [[0, 0]]
    # Max-heap: (-height, end_x)
    hp = [(0, float('inf'))]

    for x, neg_h, r in events:
        if neg_h != 0:
            heapq.heappush(hp, (neg_h, r))
        
        # Lazy deletion of expired buildings from heap top
        while hp[0][1] <= x:
            heapq.heappop(hp)
            
        cur_max = -hp[0][0]
        if res[-1][1] != cur_max:
            res.append([x, cur_max])

    return res[1:]
```

---

#### Problems

**1D concurrency and max overlap (point events)**

##### ✅ ⭐ Meeting Rooms II

Minimum rooms needed for all meetings. · [LeetCode](https://leetcode.com/problems/meeting-rooms-ii/)

*Approach 1: min-heap of end times*

```python
class Solution:
    def minMeetingRooms(self, intervals: List[Interval]) -> int:
        intervals= sorted(intervals, key = lambda x:x.start)
        heap = []
        res = 0

        for i in intervals:
            if heap and i.start >= heap[0]:
                heapq.heappop(heap)
            heapq.heappush(heap, i.end)
            res = max(res, len(heap))

        return res
```

*Approach 2: sweep line over +1 / -1 events*

```python
class Solution:
    def minMeetingRooms(self, intervals: List[Interval]) -> int:
        intervals.sort(key=lambda x: x.start)
        mp = defaultdict(list)
        for interval in intervals:
            mp[interval.start].append(1)
            mp[interval.end].append(-1)

        ans, rooms = 0, 0
        for point in sorted(mp.keys()):
            rooms  += sum(mp[point])
            ans = max(ans, rooms)

        return ans
```

**Idea:** Rooms needed = the most meetings in progress at once. The heap keeps the end times of rooms in use and frees one when the next start is ≥ the earliest end. The sweep adds +1 at a start and −1 at an end and takes the running max. Both O(n log n). Same-time ends must free a room before starts take one: the heap's >= and summing each time point first both do that.

### Pattern 3: Jump Game

#### Can you reach the end?

Track the furthest reachable index. If you ever stand beyond it, return false.

```python
def can_jump(nums):
    reach = 0
    for i, x in enumerate(nums):
        if i > reach: return False
        reach = max(reach, i + x)
    return True
```

#### Min jumps to reach end

BFS-like: at each step, expand the current "level" of reachable indices.

```python
def jump(nums):
    jumps = cur_end = farthest = 0
    for i in range(len(nums) - 1):
        farthest = max(farthest, i + nums[i])
        if i == cur_end:
            jumps += 1
            cur_end = farthest
    return jumps
```

#### Problems

**To solve:**

- ⬜ ⭐ [Jump Game](https://leetcode.com/problems/jump-game/) — track the farthest reachable index

### Pattern 4: Sorted + Two Pointers

Sort then greedily pair from both ends.

#### Boats to Save People

**Problem:** each boat carries at most **2 people** with combined weight `≤ limit`. Return the minimum number of boats.

**Approach:** sort, then two pointers from heaviest and lightest. Pair them if they fit; otherwise the boat takes only the heaviest.

```python
def num_rescue_boats(people, limit):
    people.sort()
    l, r = 0, len(people) - 1
    boats = 0
    while l <= r:
        if people[l] + people[r] <= limit:
            l += 1
        r -= 1
        boats += 1
    return boats
```

### Pattern 5: Greedy + Heap

When greedy + sort isn't enough — you need to re-prioritize after each decision.

#### Reorganize String

**Problem:** rearrange `s` so that **no two adjacent characters are the same**; return `""` if impossible (a char appearing more than `⌈n/2⌉` times can't be spaced out).

**Approach:** always place the most-frequent *remaining* char, but hold the one you just used aside for a turn so it can't be picked twice in a row — then push it back. Max-heap on counts.

```python
def reorganize(s):
    cnt = Counter(s)
    if max(cnt.values()) > (len(s) + 1) // 2: return ""
    h = [(-c, ch) for ch, c in cnt.items()]
    heapq.heapify(h)
    out = []
    prev = (0, '')
    while h:
        c, ch = heapq.heappop(h)
        out.append(ch)
        if prev[0] < 0:
            heapq.heappush(h, prev)
        prev = (c + 1, ch)
    return ''.join(out)
```

#### Huffman Coding

Build a prefix-free binary code of minimum total length. Min-heap of frequencies; pop the two smallest, merge, push back. Classic greedy with provable optimality via the interchange argument.

```python
def huffman(freqs):
    h = list(freqs.values())
    heapq.heapify(h)
    total = 0
    while len(h) > 1:
        a = heapq.heappop(h)
        b = heapq.heappop(h)
        total += a + b                           # each merge adds one bit to every symbol below it
        heapq.heappush(h, a + b)
    return total                                 # total cost = sum of freq × code length
```

### Quick reference

| Problem family                 | Sort by                           | Then…                          |
|-------------------------------|-----------------------------------|--------------------------------|
| Max non-overlap intervals      | End time                          | Pick if `start ≥ last_end`     |
| Merge intervals                | Start time                        | Extend if `start ≤ last_end`   |
| 1D Sweep Line (Concurrency)    | Event coordinate (time/x)         | Accumulate `+delta`/`-delta`   |
| 2D Sweep Line (Skyline/Union)  | X-coordinate                      | Track active state in Heap/BST |
| Jump game (reach end)          | —                                 | Track `max reach` while iterating |
| Two-pointer pairing            | Sort, scan from both ends         | Pair greedily                  |
| Stream re-prioritization       | Heap                              | Pop, decide, push back         |
| Huffman                        | Heap of frequencies               | Combine two smallest           |


## Dynamic programming

Dynamic programming is a method for solving complex problems by breaking them down into simpler subproblems. It is applicable when the problem has **overlapping subproblems** and **optimal substructure** properties. The main idea is to store the results of subproblems to avoid redundant work, which can significantly reduce the time complexity of algorithms.

### Top-down (Memoization)

In the top-down approach, we start with the original problem and recursively break it down into smaller subproblems. We use a cache (often a dictionary) to store the results of these subproblems. If we encounter the same subproblem again, we can simply return the cached result instead of recomputing it.

### Bottom-up (Tabulation)

In the bottom-up approach, we start with the smallest subproblems and iteratively build up the solution to the original problem. We typically use a table (like an array) to store the results of subproblems. This approach often involves filling out a table based on the relationships between subproblems, and it can be more space-efficient than the top-down approach.

### DP vs Greedy: When to Use Which?

Before diving into patterns, let's understand the fundamental difference between DP and Greedy.

**Problem:** You're robbing one street. You can't rob two adjacent houses (alarms will trigger). What's the most money you can take?

```
Houses: [2, 10, 11, 10, 2]
```

**Greedy Robber:** "I'll always grab the richest house still allowed!"

- Rob 11 (index 2). That blocks both 10s next to it.
- Rob 2 (index 0) and 2 (index 4).
- **Total: 15**

**DP Robber:** "Let me consider every valid combination!"

- Rob 10 (index 1) and 10 (index 3) → **20**
- **Best: 20**

**Why Greedy Failed:** taking the single biggest house blocked two neighbours that were worth more together. DP compares "rob this house + best up to i−2" with "skip it + best up to i−1" at every step, so it never commits too early.

- **When Greedy Works:** Problems with the "greedy choice property" where local optimal leads to global optimal (e.g., Activity Selection, Huffman Coding).
- **When DP is Needed:** Problems requiring exploring multiple choices where greedy fails (e.g., most optimization problems, counting problems).

### Pattern 1: Linear DP (1D)

**Why this pattern matters:** Foundation of DP. Teaches the core idea — break problem into subproblems, build the answer incrementally.

#### Example: House Robber

`nums[i]` = money in house `i`. Cannot rob two adjacent houses. Return max money.

```
nums = [2,7,9,3,1]  →  12   (rob 2 + 9 + 1)
```

#### Recurrence

At each house `i`, pick or skip:

```
f(i) = max(nums[i] + f(i+2),  f(i+1))
f(i) = 0  for i >= n
```

`f(2)` and `f(3)` recur in different branches → overlapping subproblems → memoize.

#### Recursion — O(2^n)

```python
def f(i):
    if i >= n: return 0
    return max(nums[i] + f(i+2), f(i+1))
```

#### Memoization — O(n) time, O(n) space

```python
memo = {}
def f(i):
    if i >= n: return 0
    if i in memo: return memo[i]
    memo[i] = max(nums[i] + f(i+2), f(i+1))
    return memo[i]
```

#### Tabulation — O(n) time, O(n) space

`dp[i]` = max money from index `i` onward. Fill right to left.

```python
dp = [0] * (n + 2)
for i in range(n - 1, -1, -1):
    dp[i] = max(nums[i] + dp[i+2], dp[i+1])
return dp[0]
```

#### Space-optimized — O(n) time, O(1) space

Only `dp[i+1]` and `dp[i+2]` are needed.

```python
next1 = next2 = 0
for i in range(n - 1, -1, -1):
    curr = max(nums[i] + next2, next1)
    next2, next1 = next1, curr
return next1
```

#### Pattern

Standard **Pick vs Not Pick** DP. State `f(i)`, choices = take/skip, recurrence `f(i) = max(nums[i] + f(i+2), f(i+1))`.

#### Problems

**Warm-up**

##### ✅ ⭐ Climbing Stairs

Ways to climb `n` steps taking 1 or 2 at a time. · [LeetCode](https://leetcode.com/problems/climbing-stairs/)

```python
class Solution:
    def climbStairs(self, n: int) -> int:
        if n == 1:
            return 1

        dp = [0]*n
        dp[0] = 1
        dp[1] = 2

        for i in range(2, n):
            dp[i] = dp[i-1] + dp[i-2]

        return dp[n-1]
```

**Idea:** `dp[i] = dp[i-1] + dp[i-2]`: the last move was a 1 or a 2. It's Fibonacci, so two variables give O(1) space.

##### ✅ N-th Tribonacci Number

`T(n) = T(n-1) + T(n-2) + T(n-3)`. · [LeetCode](https://leetcode.com/problems/n-th-tribonacci-number/)

```python
class Solution:
    def tribonacci(self, n: int) -> int:
        if n < 2: return n

        dp = [0] * (n + 1)
        dp[1], dp[2] = 1, 1

        for i in range(3, n + 1):
            dp[i] = dp[i-1] + dp[i-2] + dp[i-3]

        return dp[n]
```

**Idea:** Same as Fibonacci with three terms. O(n).

##### ✅ Min Cost Climbing Stairs

Cheapest way to the top, paying `cost[i]` per step used. · [LeetCode](https://leetcode.com/problems/min-cost-climbing-stairs/)

```python
class Solution:
    def minCostClimbingStairs(self, cost: List[int]) -> int:
        def fun(i):
            if i >= len(cost):
                return 0

            if i in memo:
                return memo[i]

            memo[i] = cost[i] + min(fun(i+1), fun(i+2))
            return memo[i]

        memo = {}
        return min(fun(0), fun(1))
```

**Idea:** `f(i) = cost[i] + min(f(i+1), f(i+2))`, starting from step 0 or 1. Memoised, O(n).

**Pick vs skip**

##### ✅ ⭐ House Robber

Max loot without robbing two adjacent houses. · [LeetCode](https://leetcode.com/problems/house-robber/)

```python
class Solution:
    def rob(self, nums: List[int]) -> int:
        if len(nums) == 1:
            return nums[0]

        n = len(nums)
        dp = [0]*n
        dp[0] = nums[0]
        dp[1] = max(nums[0], nums[1])

        for i in range(2, n):
            dp[i] = max(dp[i-1], nums[i] + dp[i-2])

        return dp[n-1]
```

**Idea:** `dp[i] = max(dp[i-1], nums[i] + dp[i-2])`: skip this house or rob it. O(n) time; two variables give O(1) space.

##### ✅ House Robber II

Same, but the houses are in a circle. · [LeetCode](https://leetcode.com/problems/house-robber-ii/)

```python
class Solution:
    def rob(self, nums: List[int]) -> int:
        def rob1(nums):
            if len(nums) == 1:
                return nums[0]

            n = len(nums)
            dp = [0]*n
            dp[0] = nums[0]
            dp[1] = max(nums[0], nums[1])

            for i in range(2, n):
                dp[i] = max(dp[i-1], nums[i] + dp[i-2])

            return dp[n-1]

        n = len(nums)
        if n == 1:
            return nums[0]
        x = rob1(nums[:n-1])
        y = rob1(nums[1:])
        return max(x, y)
```

**Idea:** The first and last houses can't both be robbed, so run House Robber on `nums[:-1]` and on `nums[1:]` and take the max. O(n).

**To solve:**

- ⬜ [Decode Ways](https://leetcode.com/problems/decode-ways/) — `dp[i]` from one-digit and two-digit endings; watch for 0
- ⬜ [Domino and Tromino Tiling](https://leetcode.com/problems/domino-and-tromino-tiling/) — `dp[n] = 2·dp[n-1] + dp[n-3]`, mod 1e9+7
- ⬜ ⭐ [Word Break](https://leetcode.com/problems/word-break/) — `dp[i]` = some word ends at i and `dp[i - len(word)]` holds

### Pattern 2: Longest Increasing Subsequence (LIS)

**Why this pattern matters:** Appears in version control diffs, patience sorting, box stacking. The `O(n log n)` binary-search variant is a must-know.

#### Example: Longest Increasing Subsequence

Given `nums`, return the length of the longest strictly increasing subsequence (not necessarily contiguous).

```
nums = [10, 9, 2, 5, 3, 7, 101, 18]  →  4   (2, 3, 7, 101)
```

#### Recurrence (pick vs not pick)

State `f(i, prev)` = LIS length starting at index `i`, where `prev` is the index of the last picked element (`-1` if none):

```
f(i, prev) = max(
    1 + f(i+1, i)        if prev == -1 or nums[i] > nums[prev],   # pick
    f(i+1, prev)                                                  # skip
)
f(i, prev) = 0  for i == n
```

#### Recursion — O(2^n)

```python
def f(i, prev):
    if i == n: return 0
    skip = f(i+1, prev)
    take = 0
    if prev == -1 or nums[i] > nums[prev]:
        take = 1 + f(i+1, i)
    return max(take, skip)
```

#### Memoization — O(n²) time, O(n²) space

Shift `prev` by `+1` so it indexes into a 2D table.

```python
memo = {}
def f(i, prev):
    if i == n: return 0
    if (i, prev) in memo: return memo[(i, prev)]
    skip = f(i+1, prev)
    take = 0
    if prev == -1 or nums[i] > nums[prev]:
        take = 1 + f(i+1, i)
    memo[(i, prev)] = max(take, skip)
    return memo[(i, prev)]
```

#### Tabulation — O(n²) time, O(n) space

`dp[i]` = LIS length **ending at** index `i`. Every element alone is length 1.

```python
dp = [1] * n
for i in range(n):
    for j in range(i):
        if nums[j] < nums[i]:
            dp[i] = max(dp[i], dp[j] + 1)
return max(dp)
```

#### Binary search — O(n log n) time, O(n) space

Maintain `tails`, where `tails[k]` = smallest possible tail of an increasing subsequence of length `k+1`. For each `x`, find the leftmost index in `tails` with value `>= x` and overwrite it; append if no such index. Final length of `tails` is the answer.

> `tails` is **not** an actual LIS — just a tracker of best tails.

```python
def lower_bound(arr, target):
    # leftmost index i such that arr[i] >= target, else len(arr)
    lo, hi = 0, len(arr)
    while lo < hi:
        mid = (lo + hi) // 2
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo

tails = []
for x in nums:
    i = lower_bound(tails, x)
    if i == len(tails):
        tails.append(x)
    else:
        tails[i] = x
return len(tails)
```

#### Pattern

State `f(i, prev)`, choices = take/skip with order constraint `nums[i] > nums[prev]`. The `prev`-index trick generalizes to any "subsequence with a monotonic constraint" problem.

#### Problems

**To solve:**

- ⬜ ⭐ [Longest Increasing Subsequence](https://leetcode.com/problems/longest-increasing-subsequence/) — O(n²) DP, then O(n log n) with `bisect_left` on tails

### Pattern 3: Knapsack (0/1, Unbounded, Bounded)

**Why this pattern matters:** Versatile pattern for resource allocation and subset selection. Two flavors: each item used **once** (0/1) vs. **unlimited** times (unbounded). The only structural difference is one index in the recurrence.

#### Example: 0/1 Knapsack

`weights[i]`, `values[i]` for `n` items, capacity `W`. Pick a subset (each item at most once) maximizing total value with total weight `<= W`.

```
weights = [1, 3, 4, 5]
values  = [1, 4, 5, 7]
W = 7
        →  9   (items 1 + 2: weight 3+4, value 4+5)
```

#### Recurrence — 0/1

State `f(i, w)` = max value using items `i..n-1` with remaining capacity `w`:

```
f(i, w) = max(
    f(i+1, w),                                       # skip
    values[i] + f(i+1, w - weights[i])  if w >= weights[i]    # take, move to i+1
)
f(n, w) = 0
```

Key bit: after taking item `i`, we move to `i+1` — it cannot be reused.

#### Recursion — O(2^n)

```python
def f(i, w):
    if i == n: return 0
    skip = f(i+1, w)
    take = 0
    if w >= weights[i]:
        take = values[i] + f(i+1, w - weights[i])
    return max(take, skip)
```

#### Memoization — O(n·W) time and space

```python
memo = {}
def f(i, w):
    if i == n: return 0
    if (i, w) in memo: return memo[(i, w)]
    skip = f(i+1, w)
    take = 0
    if w >= weights[i]:
        take = values[i] + f(i+1, w - weights[i])
    memo[(i, w)] = max(take, skip)
    return memo[(i, w)]
```

#### Tabulation — O(n·W) time, O(n·W) space

`dp[i][w]` = max value using items `i..n-1` with capacity `w`. Fill bottom-up from `i = n` down.

```python
dp = [[0] * (W + 1) for _ in range(n + 1)]
for i in range(n - 1, -1, -1):
    for w in range(W + 1):
        skip = dp[i+1][w]
        take = 0
        if w >= weights[i]:
            take = values[i] + dp[i+1][w - weights[i]]
        dp[i][w] = max(take, skip)
return dp[0][W]
```

#### Space-optimized — O(n·W) time, O(W) space

Each row depends only on the row below. Use a 1D `dp[w]` and iterate `w` from **high to low** so each item is used at most once.

```python
dp = [0] * (W + 1)
for i in range(n):
    for w in range(W, weights[i] - 1, -1):     # reverse — prevents reuse
        dp[w] = max(dp[w], values[i] + dp[w - weights[i]])
return dp[W]
```

#### Extension: Unbounded Knapsack

Same problem, but each item can be picked **unlimited** times.

Only change in the recurrence: when we take item `i`, we stay at `i` instead of moving to `i+1`.

```
f(i, w) = max(
    f(i+1, w),                                       # skip
    values[i] + f(i, w - weights[i])    if w >= weights[i]    # take, stay at i
)
```

Space-optimized version: iterate `w` from **low to high** so the updated `dp[w - weights[i]]` (which already includes item `i`) is reused.

```python
dp = [0] * (W + 1)
for i in range(n):
    for w in range(weights[i], W + 1):         # forward — allows reuse
        dp[w] = max(dp[w], values[i] + dp[w - weights[i]])
return dp[W]
```

#### Pattern

| Variant   | Recurrence on take | 1D loop direction |
|-----------|--------------------|--------------------|
| 0/1       | `f(i+1, w - wt)`   | `w` high → low     |
| Unbounded | `f(i,   w - wt)`   | `w` low  → high    |

Same skeleton. Loop direction is the whole trick.

#### Problems

**Unbounded knapsack (items reusable)**

##### ✅ ⭐ Coin Change

Fewest coins to make `amount`, or -1. · [LeetCode](https://leetcode.com/problems/coin-change/)

```python
class Solution:
    def coinChange(self, coins: list[int], amount: int) -> int:
        def helper(idx, amount):
            if idx == len(coins):
                if amount == 0:
                    return 0
                else:
                    return float(math.inf)

            if (idx, amount) in memo:
                return memo[(idx, amount)]

            take = float(math.inf)

            if amount - coins[idx] >= 0:
                take = 1 + helper(idx, amount - coins[idx])

            not_take = helper(idx+1, amount)

            memo[(idx, amount)] = min(take, not_take)
            return memo[(idx, amount)]

        memo = {}
        ans = helper(0, amount)
        return -1 if ans == float(math.inf) else ans
```

**Idea:** Take / skip on coin `idx`. Taking stays on the same coin (unbounded), skipping moves on. Memo on `(idx, amount)`, O(n · amount). Bottom-up 1D: `dp[a] = min(dp[a], dp[a - c] + 1)` with `a` going up.

### Pattern 4: String DP

**Why this pattern matters:** Two-string problems (diff, edit distance, alignment) all reduce to a 2D DP on indices `(i, j)`. LCS is the template — most others are 1–2 line tweaks of it.

#### Example: Longest Common Subsequence

Given strings `s1`, `s2`, return the length of the longest subsequence present in both (not necessarily contiguous).

```
s1 = "abcde"
s2 = "ace"
                →  3   ("ace")
```

#### Recurrence

State `f(i, j)` = LCS length of the prefixes `s1[:i]` and `s2[:j]` (first `i` chars of `s1`, first `j` chars of `s2`):

```
f(i, j) = 1 + f(i-1, j-1)              if s1[i-1] == s2[j-1]
        = max(f(i-1, j), f(i, j-1))    otherwise
f(i, j) = 0  if i == 0 or j == 0
```

Match → consume both. Mismatch → drop one character from either side, take the best. The answer is `f(n, m)`.

#### Recursion — O(2^(n+m))

```python
def f(i, j):
    if i == 0 or j == 0: return 0
    if s1[i-1] == s2[j-1]:
        return 1 + f(i-1, j-1)
    return max(f(i-1, j), f(i, j-1))
```

#### Memoization — O(n·m) time and space

```python
memo = {}
def f(i, j):
    if i == 0 or j == 0: return 0
    if (i, j) in memo: return memo[(i, j)]
    if s1[i-1] == s2[j-1]:
        memo[(i, j)] = 1 + f(i-1, j-1)
    else:
        memo[(i, j)] = max(f(i-1, j), f(i, j-1))
    return memo[(i, j)]
```

#### Tabulation — O(n·m) time, O(n·m) space

`dp[i][j]` = LCS of the prefixes `s1[:i]` and `s2[:j]`. Fill from `i = 1, j = 1` upward; row/col `0` are the empty-prefix base cases.

```python
    n, m = len(text1), len(text2)
    dp = [[0]*(m+1) for _ in range(n+1)]
    
    for i in range(1, n+1):
        for j in range(1, m+1):
            if text1[i-1] == text2[j-1]:
                dp[i][j] = 1 + dp[i-1][j-1]
            else:
                dp[i][j] = max(dp[i-1][j], dp[i][j-1])
        
    return dp[n][m]
```

#### Space-optimized — O(n·m) time, O(m) space

Each row depends only on the row above (`dp[i-1]`) plus the already-computed cell to the left in the current row. Keep two rows.

```python
    n, m = len(text1), len(text2)
    prev = [0]*(m+1)
    
    for i in range(1, n+1):
        curr = [0]*(m+1)
        for j in range(1, m+1):
            if text1[i-1] == text2[j-1]:
                curr[j] = 1 + prev[j-1]
            else:
                curr[j] = max(prev[j], curr[j-1])
        prev = curr

    return prev[m]
```

#### Reconstructing the LCS

Walk the `dp` table backward from `(n, m)`: on match, take the char and step to `(i-1, j-1)`; otherwise move toward the larger of `dp[i-1][j]` / `dp[i][j-1]`. Reverse at the end since we collect from the back.

```python
i, j, out = n, m, []
while i > 0 and j > 0:
    if s1[i-1] == s2[j-1]:
        out.append(s1[i-1]); i -= 1; j -= 1
    elif dp[i-1][j] >= dp[i][j-1]:
        i -= 1
    else:
        j -= 1
return "".join(reversed(out))
```

#### Pattern

State `f(i, j)` on two index pointers, branch on `s1[i] == s2[j]`. Most string DP problems (Edit Distance, SCS, Delete Operation, Palindromic Subsequence as `LCS(s, reversed(s))`) are LCS with the recurrence's recombination step swapped.

#### Problems

##### ✅ ⭐ Longest Common Subsequence

Length of the longest common subsequence of two strings. · [LeetCode](https://leetcode.com/problems/longest-common-subsequence/)

*Approach 1: memoised recursion*

```python
class Solution:
    def longestCommonSubsequence(self, text1: str, text2: str) -> int:
        def fun(i, j):
            if i==len(text1) or j==len(text2):
                return 0

            if (i,j) in memo:
                return memo[(i,j)]

            if text1[i] == text2[j]:
                memo[(i,j)] = 1 + fun(i+1,j+1)
            else:
                memo[(i,j)] =  max(fun(i,j+1),fun(i+1,j))

            return memo[(i,j)]

        memo = {}
        return fun(0, 0)
```

*Approach 2: tabulation*

```python
class Solution:
    def longestCommonSubsequence(self, text1: str, text2: str) -> int:
        n, m = len(text1), len(text2)
        dp = [[0]*(m+1) for _ in range(n+1)]

        for i in range(1, n+1):
            for j in range(1, m+1):
                if text1[i-1] == text2[j-1]:
                    dp[i][j] = 1 + dp[i-1][j-1]

                else:
                    dp[i][j] = max(dp[i-1][j], dp[i][j-1])

        return dp[n][m]
```

**Idea:** Characters match → `1 + f(i+1, j+1)`; otherwise drop one character from either string and take the max. O(n·m) time and space; keeping two rows drops it to O(m).

##### ✅ ⭐ Edit Distance

Fewest inserts, deletes and replaces to turn `word1` into `word2`. · [LeetCode](https://leetcode.com/problems/edit-distance/)

*Approach 1: memoised recursion*

```python
class Solution:
    def minDistance(self, word1: str, word2: str) -> int:
        def fun(i, j):
            if i == m:
                return n - j
            if j == n:
                return m - i

            if (i, j) in memo:
                return memo[(i, j)]
            if word1[i] == word2[j]:
                memo[(i, j)] = fun(i+1, j+1)
            else:
                memo[(i, j)] = 1 + min(fun(i, j+1), fun(i+1, j), fun(i+1, j+1))

            return memo[(i, j)]

        memo = {}
        m, n = len(word1), len(word2)
        return fun(0, 0)
```

*Approach 2: tabulation*

```python
class Solution:
    def minDistance(self, word1: str, word2: str) -> int:
        m, n = len(word1), len(word2)
        dp = [[0]*(n+1) for _ in range(m+1)]
        for i in range(n+1):
            dp[0][i] = i
        for j in range(m+1):
            dp[j][0] = j

        for i in range(1, m+1):
            for j in range(1, n+1):
                if word1[i-1] == word2[j-1]:
                    dp[i][j] = dp[i-1][j-1]
                else:
                    dp[i][j] = 1 + min(dp[i][j-1], dp[i-1][j], dp[i-1][j-1])

        return dp[m][n]
```

**Idea:** Match → no cost, move both. Otherwise `1 + min(insert, delete, replace)` = `(i, j+1)`, `(i+1, j)`, `(i+1, j+1)`. Base cases: when one string runs out, the rest of the other must be inserted or deleted. O(n·m).

- ✅ **Longest Palindromic Substring, Palindromic Substrings**: see [Two-pointer string tricks](linear.md#two-pointer-string-tricks)

### Pattern 5: State Machine DP

**Why this pattern matters:** Carry an extra state (holding / not holding, cooldown, k transactions left, etc.) alongside the index. Stock problems are the canonical family — once you nail the state diagram, the recurrence writes itself.

#### Example: Best Time to Buy and Sell Stock II

`prices[i]` = price on day `i`. Unlimited transactions allowed, but cannot hold more than one share at a time. Return max profit.

```
prices = [7, 1, 5, 3, 6, 4]  →  7   (buy 1, sell 5) + (buy 3, sell 6)
```

#### State diagram

Two states per day: `0` = not holding, `1` = holding.

```
        buy (-price)
   0 ─────────────────▶ 1
   ▲                    │
   │   sell (+price)    │
   └────────────────────┘

   self-loops on both: do nothing
```

#### Recurrence

State `f(i, holding)` = max profit from day `i` onward:

```
f(i, 0) = max(
    f(i+1, 0),                   # rest
    -prices[i] + f(i+1, 1)       # buy
)
f(i, 1) = max(
    f(i+1, 1),                   # hold
    prices[i] + f(i+1, 0)        # sell
)
f(n, *) = 0
```

#### Recursion — O(2^n)

```python
def f(i, holding):
    if i == n: return 0
    if holding:
        return max(f(i+1, 1), prices[i] + f(i+1, 0))
    return max(f(i+1, 0), -prices[i] + f(i+1, 1))
```

#### Memoization — O(n) time, O(n) space

```python
memo = {}
def f(i, holding):
    if i == n: return 0
    if (i, holding) in memo: return memo[(i, holding)]
    if holding:
        memo[(i, holding)] = max(f(i+1, 1), prices[i] + f(i+1, 0))
    else:
        memo[(i, holding)] = max(f(i+1, 0), -prices[i] + f(i+1, 1))
    return memo[(i, holding)]
```

#### Tabulation — O(n) time, O(n) space

`dp[i][s]` = max profit from day `i` onward in state `s`.

```python
dp = [[0, 0] for _ in range(n + 1)]
for i in range(n - 1, -1, -1):
    dp[i][0] = max(dp[i+1][0], -prices[i] + dp[i+1][1])
    dp[i][1] = max(dp[i+1][1],  prices[i] + dp[i+1][0])
return dp[0][0]
```

#### Space-optimized — O(n) time, O(1) space

Each day only needs the next day's two values.

```python
not_hold, hold = 0, 0
for i in range(n - 1, -1, -1):
    new_not_hold = max(not_hold, -prices[i] + hold)
    new_hold     = max(hold,      prices[i] + not_hold)
    not_hold, hold = new_not_hold, new_hold
return not_hold
```

#### Extension: extra states

The pattern scales by adding dimensions to the state:

| Variant            | Extra state              | Recurrence tweak |
|--------------------|--------------------------|------------------|
| At most `k` txns   | `k` transactions left    | decrement `k` on buy (or sell) |
| Cooldown 1 day     | after sell → skip 1 day  | sell transitions to `f(i+2, 0)` |
| Transaction fee    | constant `fee`           | subtract `fee` on sell |

#### Pattern

State = `(index, current_state)`. Transitions are the state-machine edges; recurrence picks the max over all outgoing edges from `(i, s)`. Add a dimension for every independent quantity you must track (`k`, cooldown flag, fee already paid, etc.).

#### Problems

- ✅ **Best Time to Buy and Sell Stock (one transaction)**: see [Pattern 0: Warm-up — Classic Array Problems](linear.md#pattern-0-warm-up--classic-array-problems)

**To solve:**

- ⬜ [Best Time to Buy and Sell Stock with Transaction Fee](https://leetcode.com/problems/best-time-to-buy-and-sell-stock-with-transaction-fee/) — subtract the fee when you sell

### Pattern 6: Interval DP

**The idea:** the subproblem is a contiguous range `[i, j]`. To solve it you choose a **partition point** `k` inside the range, solve the two pieces independently, and combine them. Because every range depends only on **shorter** ranges, you solve small intervals first and build up.

```
solve(i, j):
    if base case: return ...
    best = optimum over all k in [i, j) of:
              solve(i, k) + solve(k+1, j) + cost_of_combining
    return best
```

Two things change from problem to problem: **what the partition `k` means** (a split position, the last element removed, the root of a tree...) and **the combine cost**. Everything else is boilerplate.

> **Evaluation order (tabulation):** fill by increasing interval length, so all shorter intervals are ready when you need them.

---

#### Worked example: Matrix Chain Multiplication

**Problem:** You have `n` matrices to multiply in order. Matrix `i` has shape `dims[i] x dims[i+1]`. Matrix multiplication is associative — the *result* is the same regardless of how you parenthesise — but the *cost* differs. Find the cheapest parenthesisation.

Multiplying A(10×30), B(30×5), C(5×60):
- `(AB)C` → 10·30·5 + 10·5·60 = **4500**
- `A(BC)` → 30·5·60 + 10·30·60 = **27000**

Here `k` = where the chain splits. `solve(i, j)` = min cost to multiply matrices `i..j`. Splitting at `k` produces one matrix of shape `dims[i] x dims[k+1]` and another of `dims[k+1] x dims[j+1]`; combining them costs `dims[i] * dims[k+1] * dims[j+1]`.

#### Recursion

```python
def f(i, j):
    if i == j:                       # single matrix, nothing to multiply
        return 0
    best = float('inf')
    for k in range(i, j):            # split between k and k+1
        cost = f(i, k) + f(k+1, j) + dims[i] * dims[k+1] * dims[j+1]
        best = min(best, cost)
    return best
```

#### Memoization — O(n³) time, O(n²) space

```python
memo = {}
def f(i, j):
    if i == j:
        return 0
    if (i, j) in memo:
        return memo[(i, j)]
    best = float('inf')
    for k in range(i, j):
        cost = f(i, k) + f(k+1, j) + dims[i] * dims[k+1] * dims[j+1]
        best = min(best, cost)
    memo[(i, j)] = best
    return best
```

#### Tabulation — O(n³) time, O(n²) space

```python
dp = [[0] * n for _ in range(n)]
for length in range(2, n + 1):           # interval length
    for i in range(n - length + 1):
        j = i + length - 1
        dp[i][j] = float('inf')
        for k in range(i, j):
            cost = dp[i][k] + dp[k+1][j] + dims[i] * dims[k+1] * dims[j+1]
            dp[i][j] = min(dp[i][j], cost)
return dp[0][n - 1]
```

---

#### Variant: the "last operation" trick (Burst Balloons)

Sometimes splitting *forward* breaks down because each choice reshapes the problem — bursting a balloon changes its neighbours. The fix: let `k` be the **last** thing done in `[i, j]`. At that moment `i` and `j` are guaranteed to be its neighbours (everything between is gone), so the two sides become independent.

```python
# pad with 1s; dp[i][j] = max coins from the open interval (i, j)
nums = [1] + nums + [1]
n = len(nums)
dp = [[0] * n for _ in range(n)]
for length in range(2, n):
    for i in range(n - length):
        j = i + length
        for k in range(i + 1, j):        # k = last balloon burst in (i, j)
            dp[i][j] = max(dp[i][j],
                           dp[i][k] + nums[i] * nums[k] * nums[j] + dp[k][j])
return dp[0][n - 1]
```

---

#### Variant: Palindrome Partitioning II (min cuts)

**Problem:** Partition string `s` so every part is a palindrome, using the **fewest cuts**.

Here the "interval" thinking is on prefixes: `cuts[i]` = min cuts for `s[:i]`. Precompute `isPal[a][b]` (itself an interval DP), then for each end `i` try every start `j` of the last palindrome piece.

```python
n = len(s)
isPal = [[False] * n for _ in range(n)]
for i in range(n - 1, -1, -1):
    for j in range(i, n):
        if s[i] == s[j] and (j - i < 2 or isPal[i+1][j-1]):
            isPal[i][j] = True

cuts = [0] * (n + 1)
for i in range(1, n + 1):
    cuts[i] = float('inf')
    for j in range(i):
        if isPal[j][i-1]:                 # s[j:i] is a palindrome
            cuts[i] = min(cuts[i], (0 if j == 0 else cuts[j] + 1))
return cuts[n]
```

---

#### Variant: Egg Drop

**Problem:** `k` eggs, `n` floors. Find the highest safe floor with the **minimum number of trials in the worst case**. Dropping an egg from a floor either breaks it (search below with one fewer egg) or not (search above with same eggs).

`dp[e][f]` = min worst-case trials with `e` eggs and `f` floors. For each floor `x` you drop from, the worst case is `1 + max(broken, survived)`; minimise over `x`. (The naive split is O(k·n²); a binary-search-on-`x` or the "moves" reformulation makes it faster.)

```python
def f(eggs, floors):
    if floors == 0 or eggs == 1:
        return floors
    best = float('inf')
    for x in range(1, floors + 1):
        broke   = f(eggs - 1, x - 1)      # egg breaks → below
        survive = f(eggs, floors - x)     # egg survives → above
        best = min(best, 1 + max(broke, survive))
    return best
```

---

#### Recognition checklist

- Subproblem is a **contiguous range** and depends only on strictly smaller ranges
- You choose a **partition / split / last-element** inside the range and combine the pieces
- Problem involves **merging, removing, cutting, or building** something over a range

#### Complexity

Standard interval DP is **O(n³) time, O(n²) space** — two loops for the interval `(i, j)`, one for the split `k`.

### Pattern 7: Game Theory DP (Minimax)

**The idea:** two players alternate turns and **both play optimally**. The trick is to track the score from the **current player's** perspective at every state. Whatever the opponent gains on their turn is your loss, so you flip the sign as you recurse.

`dp[i][j]` = best **score advantage** (my total − opponent's total) the player to move can guarantee on the interval `[i, j]`.

#### Worked example: Predict the Winner

**Problem:** Players take turns taking a number from **either end** of `nums`. Both play to maximise their own total. Can player 1 win (or tie)?

If I take `nums[i]`, the opponent then faces `[i+1, j]` and plays optimally — their guaranteed advantage there becomes *my* deficit. So I subtract the subproblem's result:

```
dp[i][j] = max(nums[i] - dp[i+1][j],   # take left end
               nums[j] - dp[i][j-1])   # take right end
```

#### Recursion

```python
def f(i, j):
    if i == j:
        return nums[i]
    return max(nums[i] - f(i + 1, j),
               nums[j] - f(i, j - 1))

return f(0, n - 1) >= 0                  # >= 0 means player 1 wins / ties
```

#### Memoization — O(n²) time, O(n²) space

```python
memo = {}
def f(i, j):
    if i == j:
        return nums[i]
    if (i, j) in memo:
        return memo[(i, j)]
    memo[(i, j)] = max(nums[i] - f(i + 1, j),
                       nums[j] - f(i, j - 1))
    return memo[(i, j)]

return f(0, n - 1) >= 0
```

#### Tabulation — O(n²) time, O(n²) space

```python
dp = [[0] * n for _ in range(n)]
for i in range(n):
    dp[i][i] = nums[i]
for length in range(2, n + 1):
    for i in range(n - length + 1):
        j = i + length - 1
        dp[i][j] = max(nums[i] - dp[i+1][j],
                       nums[j] - dp[i][j-1])
return dp[0][n - 1] >= 0
```

### Pattern 8: Grid DP

**Why this pattern matters:** 2D state space `(r, c)` with moves in fixed directions. Common in pathfinding, counting paths, min/max cost grids. Once you have the recurrence, the table fill is mechanical.

#### Example: Minimum Path Sum

Grid of non-negative ints. Start at top-left, end at bottom-right. Each step goes **right** or **down**. Return the minimum path sum.

```
grid = [[1, 3, 1],
        [1, 5, 1],
        [4, 2, 1]]
                    →  7   (1 → 3 → 1 → 1 → 1)
```

#### Recurrence

State `f(r, c)` = min path sum from `(r, c)` to `(n-1, m-1)`:

```
f(r, c) = grid[r][c] + min(f(r+1, c), f(r, c+1))
f(n-1, m-1) = grid[n-1][m-1]
f(r, c) = +∞   if r == n or c == m   (out of bounds)
```

#### Recursion — O(2^(n+m))

```python
def f(r, c):
    if r == n or c == m: return float('inf')
    if r == n - 1 and c == m - 1: return grid[r][c]
    return grid[r][c] + min(f(r+1, c), f(r, c+1))
```

#### Memoization — O(n·m) time and space

```python
memo = {}
class Solution:
    def minPathSum(self, grid: List[List[int]]) -> int:
        def dfs(i, j):
            if  0 <= i < n and 0 <= j < m:
                if i == n-1 and j == m-1:
                    return grid[i][j]
                
                if (i, j) in memo:
                    return memo[(i, j)]
            
                memo[(i, j)] = grid[i][j] + min(dfs(i+1, j), dfs(i, j+1))
                return memo[(i, j)]
            
            return float(inf)

        memo = {}
        n, m = len(grid), len(grid[0])
        return dfs(0, 0)
```

#### Tabulation — O(n·m) time, O(n·m) space

`dp[r][c]` = min path sum from `(r, c)` onward. Fill bottom-right to top-left.

```python
    n, m = len(grid), len(grid[0])
    dp = [[float(inf)] * (m+1) for _ in range(n+1)]
    dp[n-1][m-1] = grid[n - 1][m - 1]

    for r in range(n - 1, -1, -1):
        for c in range(m - 1, -1, -1):
            if r == n - 1 and c == m - 1:
                continue

            dp[r][c] = grid[r][c] + min(dp[r + 1][c], dp[r][c + 1])

    return dp[0][0]
```

#### Space-optimized — O(n·m) time, O(m) space

Each row only needs the row below it. Keep a single 1D array and update in-place right-to-left.

```python
dp = [float('inf')] * (m + 1)
dp[m - 1] = 0  # sentinel: stepping "out of bounds right" = inf, handled by init

for r in range(n - 1, -1, -1):
    new_dp = [float('inf')] * (m + 1)
    for c in range(m - 1, -1, -1):
        down  = dp[c]           # row below, same column
        right = new_dp[c + 1]   # same row, column to the right
        new_dp[c] = grid[r][c] + min(down, right)
    dp = new_dp

return dp[0]
```

#### Variant: Unique Paths (counting)

Same grid skeleton, but count paths instead of summing costs. Recurrence becomes addition, base is `1`:

```
f(r, c) = f(r+1, c) + f(r, c+1)
f(n-1, m-1) = 1
```

```python
dp = [[1] * m for _ in range(n)]
for r in range(n - 2, -1, -1):
    for c in range(m - 2, -1, -1):
        dp[r][c] = dp[r+1][c] + dp[r][c+1]
return dp[0][0]
```

#### Pattern

State `(r, c)` + fixed move set (right/down, or 4-dir, etc.). Recurrence aggregates over allowed moves (`min` / `max` / sum / count). 1D space-opt works when transitions only touch the next row + same row.

#### Problems

##### ✅ Unique Paths

Paths from top-left to bottom-right moving right/down. · [LeetCode](https://leetcode.com/problems/unique-paths/)

```python
class Solution:
    def uniquePaths(self, m: int, n: int) -> int:
        dp = [[1]*n for _ in range(m)]
        for i in range(1, m):
            for j in range(1, n):
                dp[i][j] = dp[i-1][j] + dp [i][j-1]

        return dp[m-1][n-1]
```

**Idea:** First row and column are all 1; every other cell is `up + left`. O(m·n), or O(n) with one row. Closed form: `C(m + n - 2, m - 1)`.

### Pattern 9: Tree DP

**Why this pattern matters:** The tree structure enforces a natural subproblem order — children before parents (post-order). Every node becomes a DP state, and you propagate answers bottom-up. The key skill is deciding **what to return from each node** so the parent has exactly what it needs.

---

#### Core idea

```
dfs(node) -> (some state tuple)
    if node is None: return base case
    left  = dfs(node.left)
    right = dfs(node.right)
    # combine left, right, node.val → answer for this subtree
    return result
```

The global answer is often updated **inside** dfs, not just at the root, because the optimal solution might be rooted at any node.

---

#### Sub-pattern A: Single value return (path/diameter problems)

The function returns one number — the best value achievable going **downward** from this node. The answer that **passes through** this node is computed locally and updates a global variable.

**Template:**
```python
ans = float('-inf')

def dfs(node):
    global ans                               # or nonlocal ans inside a method
    if not node:
        return 0
    left  = max(dfs(node.left),  0)  # discard negative branches
    right = max(dfs(node.right), 0)
    ans = max(ans, left + right + node.val)  # path through this node
    return max(left, right) + node.val       # best single arm upward

dfs(root)
```

**Problems:**
- ⬜ [Binary Tree Maximum Path Sum](https://leetcode.com/problems/binary-tree-maximum-path-sum/)
- ⬜ [Longest ZigZag Path in a Binary Tree](https://leetcode.com/problems/longest-zigzag-path-in-a-binary-tree/)

---

#### Sub-pattern B: State tuple return (choose/reject at each node)

Each node has discrete states (e.g., rob or skip, camera or no camera). Return a value per state; parent picks the best combination.

**Template (House Robber III):**
```python
def dfs(node):
    if not node:
        return (0, 0)  # (robbed, skipped)
    l_rob, l_skip = dfs(node.left)
    r_rob, r_skip = dfs(node.right)

    robbed  = node.val + l_skip + r_skip   # rob this → children must be skipped
    skipped = max(l_rob, l_skip) + max(r_rob, r_skip)  # skip this → children free
    return (robbed, skipped)

l_rob, l_skip = dfs(root)
return max(l_rob, l_skip)
```





---

#### Sub-pattern C: Rerooting (answer changes with root choice)

Two-pass technique. First DFS computes subtree answers (bottom-up). Second DFS propagates answers **down** so every node knows the answer if it were the root. Used when the problem asks for something like "sum of distances from every node to all others."

**Template:**
```python
# Pass 1: compute subtree sizes / subtree-sums rooted at node 0
def dfs1(u, parent):
    for v in graph[u]:
        if v != parent:
            dfs1(v, u)
            subtree_size[u] += subtree_size[v]
            dp[u] += dp[v] + subtree_size[v]  # e.g. sum of distances

# Pass 2: reroot — push parent's contribution down to child
def dfs2(u, parent):
    for v in graph[u]:
        if v != parent:
            # moving root from u to v: nodes outside v's subtree get 1 farther
            dp[v] = dp[u] - subtree_size[v] + (n - subtree_size[v])
            dfs2(v, u)
```


---

#### Sub-pattern D: DP on tree paths / knapsack on tree

Merge children's DP tables at each node. Often O(n²) but tight — each pair of nodes is merged exactly once.



---

#### What to return checklist

| What the parent needs | Return from dfs |
|---|---|
| Best value going down | single int (height / gain) |
| Multiple exclusive states | tuple of ints |
| Subtree aggregate (sum, size, min, max) | tuple with all aggregates |
| Whether subtree satisfies a property | bool + relevant value |

---

#### Common pitfalls

- **Forgetting to clamp negatives** — if a subtree has negative contribution, return 0 (discard it), not the raw value
- **Updating global answer at wrong place** — update it inside dfs at each node, not just at the root
- **Wrong base case for None** — match the return type: if you return a tuple, None should return a tuple of neutral values

### Bitmask & Probability DP

#### Bitmask DP

Use when n ≤ 20 and you need to track which elements have been used. A bitmask integer represents the subset.

```python
dp = [INF] * (1 << n)
dp[0] = 0
for mask in range(1 << n):
    for i in range(n):
        if mask & (1 << i):
            prev = mask ^ (1 << i)
            dp[mask] = min(dp[mask], dp[prev] + cost(prev, i))
```

Bit tricks: `mask & (1<<i)` check, `mask | (1<<i)` add, `mask ^ (1<<i)` remove, `(1<<n)-1` full set.


---

#### Probability DP

`dp[state]` = probability of reaching that state. Transition multiplies by probability of each choice. Watch for floating point errors on large inputs.

```python
dp[start] = 1.0
for state in all_states:
    for each outcome with probability p:
        dp[next_state] += dp[state] * p
```


#### Problems

##### ✅ Partition to K Equal Sum Subsets

Can `nums` be split into `k` subsets with equal sums? · [LeetCode](https://leetcode.com/problems/partition-to-k-equal-sum-subsets/)

```python
class Solution:
    def canPartitionKSubsets(self, nums: List[int], k: int) -> bool:
        total = sum(nums)
        if total % k:
            return False
        target = total // k
        n = len(nums)
        dp = [-1] * (1 << n)          # dp[mask] = fill of the current bucket; -1 = unreachable
        dp[0] = 0
        for mask in range(1 << n):
            if dp[mask] < 0:
                continue
            for i in range(n):
                if not mask & (1 << i) and dp[mask] + nums[i] <= target:
                    dp[mask | (1 << i)] = (dp[mask] + nums[i]) % target
        return dp[-1] == 0
```

**Idea:** The mask is the set of numbers already used. Buckets are filled one at a time, so the only extra state is how full the current bucket is (`sum % target`). Add a number only if it fits; a full bucket wraps to 0. All numbers used with the last bucket closed means it works. O(n · 2ⁿ) time, O(2ⁿ) space.
