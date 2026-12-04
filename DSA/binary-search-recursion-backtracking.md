# Binary search, recursion and backtracking

Binary search patterns, recursion and backtracking.

## Contents

- [Binary search](#binary-search)
  - [Patterns covered](#patterns-covered)
  - [Pattern 1: Classic — Exact Match](#pattern-1-classic--exact-match)
  - [Pattern 2: Lower Bound / Upper Bound](#pattern-2-lower-bound--upper-bound)
  - [Pattern 3: Search on the Answer (Parametric)](#pattern-3-search-on-the-answer-parametric)
  - [Pattern 4: Rotated Sorted Array](#pattern-4-rotated-sorted-array)
  - [Pattern 5: 2D Matrix](#pattern-5-2d-matrix)
  - [Pattern 6: Peak / Valley](#pattern-6-peak--valley)
  - [Common pitfalls](#common-pitfalls)
  - [Quick reference](#quick-reference)
- [Recursion and backtracking](#recursion-and-backtracking)
  - [Recursion](#recursion)
  - [Backtracking — Choose / Explore / Unchoose](#backtracking--choose--explore--unchoose)

---

## Binary search

Halve the search space each step. Works when the space is sorted **or** has a monotonic predicate.

```
T T T T F F F F F          (predicate flips exactly once)
        ▲
   find the boundary
```

### Patterns covered

- Classic binary search (exact match)
- Lower bound / upper bound
- Search on the answer (parametric search)
- Binary search in a rotated array
- Binary search on a 2D matrix
- Find peak / find min in rotated

### Pattern 1: Classic — Exact Match

Sorted array, find `target` index or `-1`.

```python
def binary_search(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target: return mid
        if nums[mid] < target: lo = mid + 1
        else: hi = mid - 1
    return -1
```

**Invariant:** target, if it exists, is in `nums[lo..hi]`. Loop exits when range is empty.

> Use `mid = lo + (hi - lo) // 2` if you're worried about overflow (not an issue in Python, but a habit for C++/Java).

#### Problems

##### ✅ Binary Search

Index of `target` in a sorted array, or -1. · [LeetCode](https://leetcode.com/problems/binary-search/)

```python
class Solution:
    def search(self, nums: List[int], target: int) -> int:
        l, r = 0, len(nums) - 1
        while (l <= r):
            mid = (l+r)//2
            if nums[mid] == target:
                return mid
            elif nums[mid] > target:
                r = mid - 1
            else:
                l = mid + 1

        return -1
```

**Idea:** Closed interval `[l, r]`, loop while `l <= r`, drop the half that can't hold the target. O(log n).

### Pattern 2: Lower Bound / Upper Bound

The most useful BS form. Find a **boundary** instead of an exact match.

- **Lower bound**: smallest index `i` such that `nums[i] >= target`.
- **Upper bound**: smallest index `i` such that `nums[i] > target`.

```python
def lower_bound(nums, target):
    lo, hi = 0, len(nums)                        # [lo, hi)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < target: lo = mid + 1
        else: hi = mid
    return lo                                    # in [0, n]

def upper_bound(nums, target):
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] <= target: lo = mid + 1
        else: hi = mid
    return lo
```

Count of `target` = `upper_bound - lower_bound`.

#### Why `lo < hi` and `hi = len(nums)`?

- Half-open `[lo, hi)` avoids the `lo <= hi` infinite-loop trap with `hi = mid`.
- Result can be `n` if `target` is greater than everything.

#### Problems

##### ✅ Guess Number Higher or Lower

Find the picked number using the `guess()` API. · [LeetCode](https://leetcode.com/problems/guess-number-higher-or-lower/)

```python
class Solution:
    def guessNumber(self, n: int) -> int:
        l, r = 1, n
        while (l <= r):
            mid = (l+r)//2
            target = guess(mid)

            if target == 0:
                return mid
            elif target == -1:
                r = mid - 1
            else:
                l = mid + 1

        return r
```

**Idea:** Plain binary search on `[1, n]` where `guess()` plays the comparison. O(log n).

**To solve:**

- ⬜ [Successful Pairs of Spells and Potions](https://leetcode.com/problems/successful-pairs-of-spells-and-potions/) — sort potions; per spell, lower bound on `ceil(success / spell)`

### Pattern 3: Search on the Answer (Parametric)

The array isn't sorted, but the **answer space** is. Binary-search the answer; use a `check(x)` predicate that's monotonic in `x`.

#### Template

```python
def min_feasible(lo, hi, check):
    while lo < hi:
        mid = (lo + hi) // 2
        if check(mid): hi = mid                  # mid works → maybe smaller works
        else:          lo = mid + 1
    return lo
```

#### Example: Koko Eating Bananas

Min eating-speed `k` such that Koko finishes all piles within `h` hours. Slower speed → more hours; faster → fewer. Monotonic ⇒ BS on `k`.

```python
def min_eating_speed(piles, h):
    def can_finish(k):
        hours = sum((p + k - 1) // k for p in piles)
        return hours <= h
    lo, hi = 1, max(piles)
    while lo < hi:
        mid = (lo + hi) // 2
        if can_finish(mid): hi = mid
        else: lo = mid + 1
    return lo
```

#### Problems

##### ✅ ⭐ Koko Eating Bananas

Minimum eating speed to finish all piles within `h` hours. · [LeetCode](https://leetcode.com/problems/koko-eating-bananas/)

```python
class Solution:
    def minEatingSpeed(self, piles: List[int], h: int) -> int:
        def feasible(number):
            hour=0
            for pile in piles:
                hour += math.ceil(pile/number)
            if hour <= h:
                return True
            else:
                return False

        l, r = 1, max(piles)

        while l < r:
            mid = (l+r)//2
            if feasible(mid):
                r = mid
            else:
                l = mid+1

        return r
```

**Idea:** Hours needed only goes down as speed goes up, so binary search the speed in `[1, max(piles)]` for the first speed that fits. O(n log max). `(pile + k - 1) // k` avoids float `ceil`.

### Pattern 4: Rotated Sorted Array

Array was sorted, then rotated at some pivot.

```
nums = [4, 5, 6, 7, 0, 1, 2]
        ─────────  ─────────
         sorted L   sorted R
```

At each step, one half is sorted. Check which half is sorted, then decide whether `target` is in it.

```python
def search_rotated(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target: return mid
        if nums[lo] <= nums[mid]:                # left half sorted
            if nums[lo] <= target < nums[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:                                    # right half sorted
            if nums[mid] < target <= nums[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return -1
```

#### Find min in rotated sorted array

```python
def find_min(nums):
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] > nums[hi]: lo = mid + 1
        else: hi = mid
    return nums[lo]
```

#### Problems

##### ✅ Find Minimum in Rotated Sorted Array

Minimum of a rotated sorted array (distinct values). · [LeetCode](https://leetcode.com/problems/find-minimum-in-rotated-sorted-array/)

```python
class Solution:
    def findMin(self, nums: List[int]) -> int:
        l, r = 0, len(nums) - 1
        res = nums[0]
        while l <= r:
            if nums[l] < nums[r]:
                res = min(res, nums[l])
                return res

            mid = (l+r)//2
            res = min(res, nums[mid])
            if  nums[mid] > nums[r]:
                l = mid + 1
            else:
                r = mid - 1

        return res
```

**Idea:** If `nums[l] < nums[r]` the window is already sorted, so `nums[l]` is its min. Otherwise compare `mid` with `r`: `nums[mid] > nums[r]` means the drop (and the min) is to the right. O(log n).

**To solve:**

- ⬜ ⭐ [Search in Rotated Sorted Array](https://leetcode.com/problems/search-in-rotated-sorted-array/) — one half is always sorted: check if the target is inside it

### Pattern 5: 2D Matrix

#### Rows + cols sorted, and `M[i][m-1] < M[i+1][0]` — full sorted

Treat as a flat sorted array of length `n*m`, map index `k` → `(k // m, k % m)`. BS in O(log nm).

```python
def search_matrix(M, target):
    n, m = len(M), len(M[0])
    lo, hi = 0, n * m - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        r, c = divmod(mid, m)
        if M[r][c] == target: return True
        if M[r][c] < target: lo = mid + 1
        else: hi = mid - 1
    return False
```

#### Only rows sorted, only cols sorted (no row-row ordering)

Start at top-right (or bottom-left). O(n + m). See [Pattern 5: 2D Matrix](linear.md#pattern-5-2d-matrix).

#### Problems

##### ✅ Search a 2D Matrix

Is `target` in a matrix whose rows are sorted and chained? · [LeetCode](https://leetcode.com/problems/search-a-2d-matrix/)

```python
class Solution:
    def searchMatrix(self, matrix: List[List[int]], target: int) -> bool:
        m, n = len(matrix), len(matrix[0])
        row, col = 0, n-1
        while row < m and col >= 0:
            if matrix[row][col] == target:
                return True
            elif matrix[row][col] > target:
                col -= 1
            else:
                row += 1

        return False
```

**Idea:** Staircase search from the top-right: too big → move left, too small → move down. O(m + n). It works on Search a 2D Matrix II as-is. For this problem a single binary search over `m·n` (`r, c = divmod(mid, n)`) gets O(log(m·n)).

### Pattern 6: Peak / Valley

Find any peak (`nums[i-1] < nums[i] > nums[i+1]`) in O(log n) using "which side goes uphill."

```python
def find_peak(nums):
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < nums[mid+1]: lo = mid + 1
        else: hi = mid
    return lo
```

#### Problems

##### ✅ Find Peak Element

Index of any element bigger than its neighbours, in O(log n). · [LeetCode](https://leetcode.com/problems/find-peak-element/)

```python
class Solution:
    def findPeakElement(self, nums: List[int]) -> int:
        l, r = 0, len(nums) - 1
        while l < r:
            mid = (l + r) // 2
            if nums[mid] < nums[mid + 1]:
                l = mid + 1
            else:
                r = mid
        return l
```

**Idea:** Out-of-range neighbours count as -∞. If `nums[mid] < nums[mid+1]` you're going uphill, so a peak sits to the right; otherwise `mid` or something left of it is a peak. O(log n).

### Common pitfalls

| Pitfall                                         | Fix                                                                    |
| ----------------------------------------------- | ---------------------------------------------------------------------- |
| Infinite loop with`hi = mid` and `lo <= hi` | Use`lo < hi` + `hi = len(nums)` (half-open)                        |
| Off-by-one (`mid - 1` vs `mid`)             | Match`hi` init to interval style (closed vs open)                    |
| Overflow (C++/Java)                             | `mid = lo + (hi - lo) // 2`                                          |
| Missing duplicates                              | When`nums[lo] == nums[mid] == nums[hi]`, `lo++; hi--` (rotated II) |
| Predicate not monotonic                         | Search-on-answer needs`check(x)` to be monotonic                     |

### Quick reference

| Pattern           | Search space        | Predicate              |
| ----------------- | ------------------- | ---------------------- |
| Exact match       | Sorted array        | `==`                 |
| Lower/upper bound | Sorted array        | `>=` / `>`         |
| Search on answer  | Answer range        | `check(x)` monotonic |
| Rotated array     | Sorted-then-rotated | Which half is sorted   |
| 2D matrix         | `n*m` flat        | Same as 1D             |
| Peak              | Unsorted            | Slope direction        |


## Recursion and backtracking

Recursion = define `f(input)` in terms of `f(smaller_input)` + base case.  
Backtracking = recursion + "undo choice and try another."

### Recursion

```
                   ┌─ Base case → return
recursive call ────┤
                   └─ Decompose → recurse → combine
```

Every recursive function needs:

1. **Base case** — when to stop.
2. **Recursive case** — call self with smaller input.
3. **Combine** — use the recursive result.

#### Example: factorial

```python
def fact(n):
    if n <= 1: return 1
    return n * fact(n - 1)
```

#### Example: reverse a string

```python
def rev(s):
    if len(s) <= 1: return s
    return rev(s[1:]) + s[0]
```

### Backtracking — Choose / Explore / Unchoose

Build a solution incrementally in a shared `path`. At each step: **choose** a candidate, **explore** deeper, then **unchoose** (undo) so the next candidate starts from a clean state.

```python
def backtrack(path):
    if is_solution(path):
        record(path)
        return
    for choice in choices(path):
        path.append(choice)      # choose
        backtrack(path)          # explore
        path.pop()               # unchoose
```

#### Combination Sum

Explore with `i` (not `i + 1`) so the same element can be reused, and let the base case check the running total.

```python
def combination_sum(candidates, target):
    res, path = [], []

    def backtrack(start, remaining):
        if remaining == 0:
            res.append(path[:])
            return
        if remaining < 0:                # prune: overshot the target
            return
        for i in range(start, len(candidates)):
            path.append(candidates[i])                   # choose
            backtrack(i, remaining - candidates[i])      # explore (i → reuse allowed)
            path.pop()                                   # unchoose

    backtrack(0, target)
    return res
```

#### Permutations

Order matters, so every step may pick any element not already in `path` — track a `used` array instead of a start index.

```python
def permute(nums):
    res, path = [], []
    used = [False] * len(nums)

    def backtrack():
        if len(path) == len(nums):       # record only full-length permutations
            res.append(path[:])
            return
        for i in range(len(nums)):
            if used[i]:
                continue
            used[i] = True               # choose
            path.append(nums[i])
            backtrack()                  # explore
            path.pop()                   # unchoose
            used[i] = False

    backtrack()
    return res
```

#### Pruning duplicates

Sort the input first, then skip a candidate equal to its left neighbour **within the same recursion level**:

```python
for i in range(start, len(nums)):
    if i > start and nums[i] == nums[i - 1]:   # skip duplicate at this level
        continue
    ...
```

For permutations, the "same level" check becomes: skip `nums[i]` if `nums[i] == nums[i-1] and not used[i-1]` (its identical twin hasn't been placed yet on this path).

#### Problems

**Combinations**

##### ✅ ⭐ Combination Sum

Combinations that sum to `target`; each number reusable. · [LeetCode](https://leetcode.com/problems/combination-sum/)

```python
class Solution:
    def combinationSum(self, nums: List[int], target: int) -> List[List[int]]:
        def dfs(start, target):
            if target == 0:
                res.append(list(candidate))
            for i in range(start, n):
                if (target - nums[i]) >= 0:
                    candidate.append(nums[i])
                    dfs(i, target - nums[i])
                    candidate.pop()

        res, candidate = [], []
        n = len(nums)
        dfs(0, target)
        return res
```

**Idea:** Recurse with `i` (not `i + 1`) so the same number can be picked again. Sorting first lets you `break` as soon as a number overshoots.

##### ✅ Letter Combinations of a Phone Number

All letter strings a digit string could spell. · [LeetCode](https://leetcode.com/problems/letter-combinations-of-a-phone-number/)

```python
class Solution:
    def letterCombinations(self, digits: str) -> List[str]:
        mp = {
            "2": "abc",
            "3": "def",
            "4": "ghi",
            "5": "jkl",
            "6": "mno",
            "7": "pqrs",
            "8": "tuv",
            "9": "wxyz",
        }
        ans = []

        def dfs(idx, s):
            if idx == len(digits):
                ans.append(s)
                return

            for ch in mp[digits[idx]]:
                dfs(idx+1, s+ch)

        if len(digits) == 0:
            return []
        dfs(0, "")
        return ans
```

**Idea:** One recursion level per digit, one branch per letter. O(4ⁿ · n).

**Note:** your map had `"qprs"` for 7; fixed to `"pqrs"` so the output comes out in alphabetical order.

**Grids and boards**

##### ✅ ⭐ Word Search

Can `word` be traced through adjacent cells, using each cell once? · [LeetCode](https://leetcode.com/problems/word-search/)

```python
class Solution:
    def exist(self, board: List[List[str]], word: str) -> bool:
        def dfs(i, j, string):
            char = board[i][j]
            board[i][j] = "#"
            if len(string) == len(word):
                board[i][j] = char
                return string == word

            dirn = [(0, 1), (1, 0), (0, -1), (-1, 0)]
            res = False
            for di in dirn:
                I = i + di[0]
                J = j + di[1]

                if 0 <= I < rows and 0 <=J < cols and board[I][J] != "#":
                    res = res or dfs(I, J, string+board[I][J])

            board[i][j] = char
            return res

        rows = len(board)
        cols = len(board[0])

        for i in range(rows):
            for j in range(cols):
                if board[i][j] == word[0]:
                    res = dfs(i, j, word[0])
                    if res == True:
                        return res

        return False
```

**Idea:** DFS from every matching start, marking cells `#` while they're on the path and restoring them on the way back. Comparing one character at a time (`board[I][J] == word[k]`) prunes far earlier than building and comparing whole strings. O(m·n·4ᴸ).

**To solve:**

- ⬜ [Combination Sum III](https://leetcode.com/problems/combination-sum-iii/) — pick from 1..9 with a start index; stop at length `k`, record when the sum hits `n`
