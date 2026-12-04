# Linear structures

Arrays, strings, hashing, sorting, stacks and queues.

## Contents

- [Arrays](#arrays)
  - [Pattern 0: Warm-up — Classic Array Problems](#pattern-0-warm-up--classic-array-problems)
  - [Pattern 1: Prefix Sums](#pattern-1-prefix-sums)
  - [Pattern 2: Two Pointers](#pattern-2-two-pointers)
  - [Pattern 3: Sliding Window](#pattern-3-sliding-window)
  - [Pattern 4: Kadane's Algorithm](#pattern-4-kadanes-algorithm)
  - [Pattern 5: 2D Matrix](#pattern-5-2d-matrix)
- [Strings](#strings)
  - [Frequency counting](#frequency-counting)
  - [Sliding window + hashmap](#sliding-window--hashmap)
  - [Rolling hash (Rabin–Karp)](#rolling-hash-rabinkarp)
  - [Canonical key → hashmap grouping](#canonical-key--hashmap-grouping)
  - [Two-pointer string tricks](#two-pointer-string-tricks)
- [Hashing](#hashing)
  - [Value → index / seen-before map](#value--index--seen-before-map)
  - [Set for membership / dedup](#set-for-membership--dedup)
  - [Questions](#questions)
  - [Quick reference](#quick-reference)
- [Sorting](#sorting)
  - [Built-in](#built-in)
  - [Counting sort — O(n + k)](#counting-sort--on--k)
  - [Merge Sort](#merge-sort)
  - [Quick Sort](#quick-sort)
  - [Quickselect](#quickselect)
- [Stacks](#stacks)
  - [Stack (LIFO)](#stack-lifo)
  - [Matching Pairs](#matching-pairs)
  - [Expression Evaluation](#expression-evaluation)
  - [Stack as Recursion Substitute](#stack-as-recursion-substitute)
  - [Min Stack — O(1) min](#min-stack--o1-min)
  - [Monotonic Stack — Next Greater / Smaller](#monotonic-stack--next-greater--smaller)
- [Queues](#queues)
  - [Queue (FIFO)](#queue-fifo)
  - [BFS](#bfs)
  - [Circular Queue / Ring Buffer](#circular-queue--ring-buffer)
  - [Queue from Two Stacks (and vice versa)](#queue-from-two-stacks-and-vice-versa)
  - [Monotonic Deque — Sliding Window Max/Min](#monotonic-deque--sliding-window-maxmin)

---

## Arrays

Core sequential container. Most patterns reduce to: traverse once, maintain a window or two pointers, accumulate prefix info, or sort and scan.

### Pattern 0: Warm-up — Classic Array Problems

Single-pass tricks, in-place rewrites, and clever index/value math. Good for building the reflex of "scan once, track a counter, swap in place."

#### Problems

##### ✅ ⭐ Best Time to Buy and Sell Stock

Max profit from one buy followed by one later sell. · [LeetCode](https://leetcode.com/problems/best-time-to-buy-and-sell-stock/)

```python
class Solution:
    def maxProfit(self, prices: List[int]) -> int:
        minm, profit = float(math.inf), 0
        for price in prices:
            minm = min(minm, price)
            profit = max(profit, price-minm)

        return profit
```

**Idea:** Track the cheapest price so far; the best sell today is `price - min_so_far`. O(n) time, O(1) space.

**To solve:**

- ⬜ [Kids With the Greatest Number of Candies](https://leetcode.com/problems/kids-with-the-greatest-number-of-candies/) — compare `c + extraCandies` with `max(candies)`
- ⬜ [Can Place Flowers](https://leetcode.com/problems/can-place-flowers/) — greedy: plant whenever the cell and both neighbours are empty
- ⬜ [Increasing Triplet Subsequence](https://leetcode.com/problems/increasing-triplet-subsequence/) — keep the smallest `first` and `second` so far; any value above `second` wins

### Pattern 1: Prefix Sums

`prefix[i]` = sum of `nums[0..i-1]`. Range sum `nums[l..r]` = `prefix[r+1] - prefix[l]` in O(1).

```
nums   = [3, 1, 4, 1, 5, 9, 2]
prefix = [0, 3, 4, 8, 9, 14, 23, 25]
                   ▲           ▲
        sum(2..5) = prefix[6] - prefix[2] = 23 - 4 = 19
```

```python
prefix = [0] * (n + 1)
for i in range(n):
    prefix[i+1] = prefix[i] + nums[i]

def range_sum(l, r):           # inclusive
    return prefix[r+1] - prefix[l]
```

#### Variants

- **Suffix sum**: build right-to-left for "from i to end" queries.
- **Prefix XOR / product**: same idea with `^` or `*`.
- **2D prefix sum**: `psum[r][c] = nums[r][c] + psum[r-1][c] + psum[r][c-1] - psum[r-1][c-1]`.

#### Problems

##### ✅ ⭐ Product of Array Except Self

`ans[i]` = product of every element except `nums[i]`, without division. · [LeetCode](https://leetcode.com/problems/product-of-array-except-self/)

```python
class Solution:
    def productExceptSelf(self, nums: List[int]) -> List[int]:
        n = len(nums)
        pre_prod = [1] + [1]*n
        post_prod = [1]*n + [1]
        for i in range(n):
            pre_prod[i+1] = pre_prod[i]*nums[i]
            post_prod[n-(i+1)] = post_prod[n-i]*nums[n-(i+1)]

        ans = []
        for i in range(n):
            ans.append(pre_prod[i]*post_prod[i+1])

        return ans
```

**Idea:** `ans[i] = prefix_product[i] * suffix_product[i+1]`. O(n) time. Can drop to O(1) extra space by writing the prefix pass into `ans` and multiplying the suffix in on a second, backward pass.

**To solve:**

- ⬜ [Find Pivot Index](https://leetcode.com/problems/find-pivot-index/) — left sum vs `total - left - nums[i]`
- ⬜ [Find the Highest Altitude](https://leetcode.com/problems/find-the-highest-altitude/) — running prefix sum of the gains; track the max, starting at 0

### Pattern 2: Two Pointers

Two indices walking the array — usually one of:

- **Opposite ends** moving inward (sorted array, pair sum)
- **Same direction** at different speeds (in-place rewrite, dedup)
- **Fast / slow** (cycle / midpoint)

#### Example: Two Sum II (sorted array)

```
nums = [2, 7, 11, 15], target = 9
        L            R       L=2, R=15, sum=17 > 9 → R--
        L     R              L=2, R=11, sum=13 > 9 → R--
        L  R                 L=2, R=7,  sum=9  → answer (1, 2)
```

```python
def two_sum_sorted(nums, target):
    l, r = 0, len(nums) - 1
    while l < r:
        s = nums[l] + nums[r]
        if s == target: return [l + 1, r + 1]   # 1-indexed (LeetCode 167)
        if s < target: l += 1
        else: r -= 1
    return [-1, -1]
```

#### Same-direction (in-place rewrite)

`write` lags `read`. Used for dedup, partition, remove element.

```python
def remove_duplicates(nums):           # sorted input
    write = 0
    for read in range(len(nums)):
        if read == 0 or nums[read] != nums[read-1]:
            nums[write] = nums[read]
            write += 1
    return write
```

#### Problems

##### ✅ ⭐ 3Sum

All unique triplets that sum to 0. · [LeetCode](https://leetcode.com/problems/3sum/)

```python
class Solution:
    def threeSum(self, nums: List[int]) -> List[List[int]]:
        nums.sort()
        n = len(nums)
        ans = set()
        for i in range(n-2):
            j, k = i+1, n-1
            while j < k:
                sum = nums[i] + nums[j] + nums[k]
                if sum == 0:
                    ans.add((nums[i], nums[j], nums[k]))
                    k -= 1
                    j += 1

                elif sum > 0:
                    k -= 1
                else:
                    j += 1

        return list(ans)
```

**Idea:** Sort, fix `nums[i]`, then two-pointer the rest for `-nums[i]`. A set removes duplicate triplets. O(n²) time. To skip the set, jump over equal values for `i` and after each match move `j` past duplicates.

**To solve:**

- ⬜ ⭐ [Container With Most Water](https://leetcode.com/problems/container-with-most-water/) — always move the shorter side inward
- ⬜ [Move Zeroes](https://leetcode.com/problems/move-zeroes/) — write non-zeros forward, fill the tail with 0
- ⬜ [Max Number of K-Sum Pairs](https://leetcode.com/problems/max-number-of-k-sum-pairs/) — sort + two pointers from both ends, or count complements in a hashmap

### Pattern 3: Sliding Window

#### Fixed Size

Window of exactly `k`. Slide one step → add new element, drop oldest. O(n) instead of O(n·k).

```
nums = [2, 1, 5, 1, 3, 2], k = 3

[2 1 5] 1 3 2     sum = 8
 2 [1 5 1] 3 2    sum = 7    (add 1, drop 2)
 2  1 [5 1 3] 2   sum = 9    (add 3, drop 1)
 2  1  5 [1 3 2]  sum = 6    (add 2, drop 5)

max = 9
```

```python
def max_sum_k(nums, k):
    window = sum(nums[:k])
    best = window
    for i in range(k, len(nums)):
        window += nums[i] - nums[i-k]
        best = max(best, window)
    return best
```

#### Problems

**To solve:**

- ⬜ [Maximum Average Subarray I](https://leetcode.com/problems/maximum-average-subarray-i/) — max average of any subarray of length `k`
- ⬜ [Maximum Number of Vowels in a Substring of Given Length](https://leetcode.com/problems/maximum-number-of-vowels-in-a-substring-of-given-length/) — fixed window of size k; add the new char, drop the old one

---

#### Variable Size

Window grows/shrinks based on a condition. Right pointer expands; left pointer shrinks while the window is invalid.

```
                grow ──▶
   [L ─────────── R]
        shrink ◀──    while invalid
```

#### Template

```python
def variable_window(nums, condition):
    l = 0
    best = 0
    state = init_state()
    for r in range(len(nums)):
        update(state, nums[r])              # include nums[r]
        while not condition(state):
            update_remove(state, nums[l])   # drop nums[l]
            l += 1
        best = max(best, r - l + 1)         # window is now valid
    return best
```

#### Example: Longest Substring Without Repeating Characters

```python
def length_of_longest_substring(s):
    seen = {}            # char -> last index
    l = 0
    best = 0
    for r, ch in enumerate(s):
        if ch in seen and seen[ch] >= l:
            l = seen[ch] + 1
        seen[ch] = r
        best = max(best, r - l + 1)
    return best
```

#### Problems

**To solve:**

- ⬜ ⭐ [Longest Substring Without Repeating Characters](https://leetcode.com/problems/longest-substring-without-repeating-characters/) — shrink from the left while a char repeats
- ⬜ [Longest Repeating Character Replacement](https://leetcode.com/problems/longest-repeating-character-replacement/) — window is valid while `len - max_freq <= k`
- ⬜ ⭐ [Minimum Window Substring](https://leetcode.com/problems/minimum-window-substring/) — expand until valid, then shrink; track how many chars are satisfied
- ⬜ [Max Consecutive Ones III](https://leetcode.com/problems/max-consecutive-ones-iii/) — longest window with at most k zeros
- ⬜ [Longest Subarray of 1's After Deleting One Element](https://leetcode.com/problems/longest-subarray-of-1s-after-deleting-one-element/) — longest window with at most one zero; answer is window length - 1

### Pattern 4: Kadane's Algorithm

Max sum contiguous subarray in O(n). At each index, decide: extend previous subarray or restart at current.

```
nums    = [-2, 1, -3, 4, -1, 2, 1, -5, 4]
curr    = [-2, 1, -2, 4,  3, 5, 6,  1, 5]
best    = [-2, 1,  1, 4,  4, 5, 6,  6, 6]

answer = 6   ([4, -1, 2, 1])
```

```python
def max_subarray(nums):
    curr = best = nums[0]
    for x in nums[1:]:
        curr = max(x, curr + x)        # extend or restart
        best = max(best, curr)
    return best
```

#### Variant: Max Product Subarray

Track both max and min (negative × negative flips).

```python
def max_product(nums):
    curr_max = curr_min = best = nums[0]
    for x in nums[1:]:
        if x < 0:
            curr_max, curr_min = curr_min, curr_max
        curr_max = max(x, curr_max * x)
        curr_min = min(x, curr_min * x)
        best = max(best, curr_max)
    return best
```

#### Variant: Max Circular Subarray Sum

Answer is `max(kadane(nums), total - kadane_min(nums))`. The second term handles the wrap-around case (remove min subarray). Edge case: if all negative, fall back to `kadane(nums)`.

```python
def max_circular(nums):
    total = sum(nums)
    max_kadane = kadane(nums, mode='max')
    min_kadane = kadane(nums, mode='min')
    if max_kadane < 0:
        return max_kadane
    return max(max_kadane, total - min_kadane)
```

#### Problems

**To solve:**

- ⬜ ⭐ [Maximum Subarray](https://leetcode.com/problems/maximum-subarray/) — largest sum of a contiguous subarray
- ⬜ [Maximum Product Subarray](https://leetcode.com/problems/maximum-product-subarray/) — track both max and min ending here; a negative swaps them

- ✅ **Best Time to Buy and Sell Stock**: see [Pattern 0: Warm-up — Classic Array Problems](#pattern-0-warm-up--classic-array-problems) (Kadane on daily price differences)

### Pattern 5: 2D Matrix

#### Traverse

Row-major, column-major, diagonals, spiral. Indices: `(r, c)` with `0 <= r < n, 0 <= c < m`.

#### Common ops

```python
# transpose in-place (square matrix)
for r in range(n):
    for c in range(r+1, n):
        M[r][c], M[c][r] = M[c][r], M[r][c]

# rotate 90° clockwise = transpose + reverse each row
for row in M: row.reverse()

# spiral order
def spiral(M):
    res = []
    top, bottom, left, right = 0, len(M)-1, 0, len(M[0])-1
    while top <= bottom and left <= right:
        for c in range(left, right+1): res.append(M[top][c])
        top += 1
        for r in range(top, bottom+1): res.append(M[r][right])
        right -= 1
        if top <= bottom:
            for c in range(right, left-1, -1): res.append(M[bottom][c])
            bottom -= 1
        if left <= right:
            for r in range(bottom, top-1, -1): res.append(M[r][left])
            left += 1
    return res
```

#### Search a sorted matrix (rows + cols sorted)

Start from top-right (or bottom-left). Move left if too big, down if too small. O(n + m).

```python
def search_matrix(M, target):
    r, c = 0, len(M[0]) - 1
    while r < len(M) and c >= 0:
        if M[r][c] == target: return True
        if M[r][c] > target: c -= 1
        else: r += 1
    return False
```

#### Problems

##### ✅ ⭐ Spiral Matrix

Return all elements in spiral order. · [LeetCode](https://leetcode.com/problems/spiral-matrix/)

```python
class Solution:
    def spiralOrder(self, matrix: List[List[int]]) -> List[int]:
        right, left, top, bottom = len(matrix[0]), 0, 0, len(matrix)

        ans = []
        while top < bottom and left < right:
            for i in range(left, right):
                ans.append(matrix[top][i])
            top += 1

            for i in range(top, bottom):
                ans.append(matrix[i][right-1])
            right -= 1

            if not (left < right and top < bottom):
                break

            for i in range(right-1, left-1, -1):
                ans.append(matrix[bottom-1][i])
            bottom -= 1

            for i in range(bottom-1, top-1, -1):
                ans.append(matrix[i][left])
            left += 1

        return ans
```

**Idea:** Keep four walls (`top`, `bottom`, `left`, `right`). Walk right, down, left, up, pulling each wall in after its pass. The mid-loop check stops a single leftover row or column from being read twice. O(m·n).

**To solve:**

- ⬜ [Rotate Image](https://leetcode.com/problems/rotate-image/) — transpose, then reverse each row
- ⬜ [Set Matrix Zeroes](https://leetcode.com/problems/set-matrix-zeroes/) — use the first row and column as marker storage

- ✅ **Word Search**: see [Backtracking — Choose / Explore / Unchoose](binary-search-recursion-backtracking.md#backtracking--choose--explore--unchoose) (DFS + backtracking)


## Strings

Strings are immutable char arrays, so **every array pattern above applies directly** — two pointers, sliding window, prefix sums. Below are the string-specific idioms, most built on a char-count map. (General hash-table internals — chaining vs open addressing, why O(1) — live in [python.md](python.md#dictionary). Sorting itself — built-in, counting sort, merge/quick sort, quickselect — lives in [Sorting](#sorting).)

### Frequency counting

A hashmap (`char → count`) or a fixed-size array (`[0]*26` for lowercase, `[0]*128` for ASCII) answers "is this char count what we need?" in O(1).

```python
from collections import Counter

cnt = Counter("aabbc")        # {'a':2, 'b':2, 'c':1}
cnt['z']                       # 0  (defaults, no KeyError)

def char_count(s):             # fixed-size array — faster for lowercase ASCII
    cnt = [0] * 26
    for ch in s:
        cnt[ord(ch) - ord('a')] += 1
    return cnt
```

#### Problems

##### ✅ Determine if Two Strings Are Close

Can one word become the other by swapping any two characters, or by swapping every `a` with every `b` (for letters already present)? · [LeetCode](https://leetcode.com/problems/determine-if-two-strings-are-close/)

```python
class Solution:
    def closeStrings(self, word1: str, word2: str) -> bool:
        c1, c2 = Counter(word1), Counter(word2)
        return c1.keys() == c2.keys() and sorted(c1.values()) == sorted(c2.values())
```

**Idea:** The first move reorders freely; the second swaps counts between existing letters. So the words are close iff they use the same set of letters and have the same multiset of counts. O(n) time, O(1) extra space (at most 26 letters).

**To solve:**

- ⬜ [Unique Number of Occurrences](https://leetcode.com/problems/unique-number-of-occurrences/) — count values, then check the counts are all distinct with a set

### Sliding window + hashmap

Most "find substring with property X" problems = a variable window over `s` with a `Counter` tracking the window's char counts.

```python
def window_substring(s, target):
    need = Counter(target)
    have = Counter()
    matched = 0                                     # chars that meet need
    l, best = 0, ""
    for r, ch in enumerate(s):
        have[ch] += 1
        if ch in need and have[ch] == need[ch]:
            matched += 1
        while matched == len(need):                  # valid → shrink
            if best == "" or r - l + 1 < len(best):
                best = s[l:r+1]
            have[s[l]] -= 1
            if s[l] in need and have[s[l]] < need[s[l]]:
                matched -= 1
            l += 1
    return best
```

#### Problems

- ↪ **Minimum Window Substring**: see [Pattern 3: Sliding Window](#pattern-3-sliding-window)

### Rolling hash (Rabin–Karp)

Hash a fixed-size window in O(1) amortized — for substring search, duplicate detection, repeated-DNA. Slide right by dropping the leading char and adding the trailing one:

```
hash_new = (hash_old - s[l]·b^(k-1)) · b + s[r+1]     # all mod a large prime
```

```python
def rabin_karp(s, t):                  # find t in s
    n, m = len(s), len(t)
    if m > n: return -1
    BASE, MOD = 256, (1 << 61) - 1
    pow_m = pow(BASE, m, MOD)
    th = sh = 0
    for i in range(m):
        th = (th * BASE + ord(t[i])) % MOD
        sh = (sh * BASE + ord(s[i])) % MOD
    if sh == th and s[:m] == t: return 0
    for i in range(m, n):
        sh = (sh * BASE + ord(s[i]) - ord(s[i-m]) * pow_m) % MOD
        if sh == th and s[i-m+1:i+1] == t: return i - m + 1
    return -1
```

### Canonical key → hashmap grouping

Map each string to a key so strings sharing structure land in the same bucket. **Anagram grouping is the classic case** — the key is the sorted string (or a 26-int count tuple).

| Problem | Canonical key |
|---|---|
| Anagrams | sorted string / count tuple |
| Group shifted strings | tuple of diffs `(s[i+1]-s[i]) mod 26` |
| Isomorphic strings | pattern of first-occurrence indices |
| Word pattern | bijection between pattern char and word |

```python
from collections import defaultdict

def group_anagrams(strs):
    groups = defaultdict(list)
    for s in strs:
        groups[tuple(sorted(s))].append(s)       # anagrams share a sorted key
    return list(groups.values())

def is_isomorphic(s, t):
    if len(s) != len(t): return False
    s2t, t2s = {}, {}
    for a, b in zip(s, t):
        if s2t.get(a, b) != b or t2s.get(b, a) != a:
            return False
        s2t[a], t2s[b] = b, a
    return True
```

> Two strings are anagrams iff `Counter(s) == Counter(t)` — the O(1)-check special case of the same idea.

#### Problems

##### ✅ Valid Anagram

Are `s` and `t` anagrams of each other? · [LeetCode](https://leetcode.com/problems/valid-anagram/)

```python
class Solution:
    def isAnagram(self, s: str, t: str) -> bool:
        if len(s) != len(t):
            return False

        counter = defaultdict(int)
        for ss in s:
            counter[ss] +=1

        for tt in t:
            counter[tt] -= 1
            if counter[tt] < 0:
                return False
        return True
```

**Idea:** Count letters of `s`, subtract letters of `t`; any count going negative means a mismatch. O(n) time, O(1) space (26 letters). One-liner: `Counter(s) == Counter(t)`.

##### ✅ ⭐ Group Anagrams

Group words that are anagrams of each other. · [LeetCode](https://leetcode.com/problems/group-anagrams/)

```python
class Solution:
    def groupAnagrams(self, strs: List[str]) -> List[List[str]]:
        def helper(s):
            count = [0]*26
            for ss in s:
                count[ord(ss)-ord('a')] += 1
            return count

        groups = defaultdict(list)
        for s in strs:
            key = helper(s)
            groups[tuple(key)].append(s)

        return list(groups.values())
```

**Idea:** Canonical key = tuple of 26 letter counts, so all anagrams land in the same bucket. O(n·k) for n words of length k (sorting each word as the key costs O(n·k log k)).

### Two-pointer string tricks

```python
def is_palindrome(s):                       # ignore non-alphanumerics, case
    s = [c.lower() for c in s if c.isalnum()]
    l, r = 0, len(s) - 1
    while l < r:
        if s[l] != s[r]: return False
        l += 1; r -= 1
    return True

def longest_palindrome(s):                  # expand from each center
    def expand(l, r):
        while l >= 0 and r < len(s) and s[l] == s[r]:
            l -= 1; r += 1
        return s[l+1:r]
    best = ""
    for i in range(len(s)):
        for cand in (expand(i, i), expand(i, i+1)):   # odd + even centers
            if len(cand) > len(best): best = cand
    return best
```

#### Problems

##### ✅ Merge Strings Alternately

Interleave two strings letter by letter; append the leftover tail. · [LeetCode](https://leetcode.com/problems/merge-strings-alternately/)

```python
class Solution:
    def mergeAlternately(self, word1: str, word2: str) -> str:
        n, m = len(word1), len(word2)
        res = []
        i = j = 0
        res = ""
        while i < n or j < m:
            if i < n:
                res += word1[i]
            if j < m:
                res += word2[j]
            i += 1
            j += 1

        return res
```

**Idea:** One index walks both strings. O(n + m). Building a list and `''.join` avoids repeated string copies.

##### ✅ Valid Palindrome

Is it a palindrome after dropping non-alphanumerics and ignoring case? · [LeetCode](https://leetcode.com/problems/valid-palindrome/)

```python
class Solution:
    def isPalindrome(self, s: str) -> bool:
        l, r = 0, len(s) - 1
        while l<r:
            if not s[l].isalnum():
                l += 1
                continue
            if not s[r].isalnum():
                r -= 1
                continue
            if s[l].lower() != s[r].lower():
                return False
            l += 1
            r -= 1

        return True
```

**Idea:** Two pointers from both ends; skip characters that aren't letters or digits. O(n) time, O(1) space.

##### ✅ ⭐ Longest Palindromic Substring

Return the longest palindromic substring. · [LeetCode](https://leetcode.com/problems/longest-palindromic-substring/)

```python
class Solution:
    def longestPalindrome(self, s: str) -> str:
        res = ""
        n = len(s)

        for i in range(0, n):
            # odd length
            l, r = i, i
            while l >=0 and r < n and s[l] == s[r]:
                l -= 1
                r += 1
            if r-l-1 > len(res):
                res = s[l+1:r]

            # even length
            l, r = i, i + 1
            while l >=0 and r < n and s[l] == s[r]:
                l -= 1
                r += 1
            if r-l-1 > len(res):
                res = s[l+1:r]

        return res
```

**Idea:** Expand around every center: `2n - 1` centers (each char for odd length, each gap for even). O(n²) time, O(1) space. Manacher ([Manacher's algorithm](advanced.md#manachers-algorithm-longest-palindrome-in-on)) does it in O(n).

##### ✅ Palindromic Substrings

Count all palindromic substrings. · [LeetCode](https://leetcode.com/problems/palindromic-substrings/)

```python
class Solution:
    def countSubstrings(self, s: str) -> int:
        n = len(s)
        dp = [[False]*n for _ in range(n)]
        res = 0

        for i in range(n - 1, -1, -1):
            for j in range(i, n):
                if s[i] == s[j] and (j - i <=2 or dp[i+1][j-1]):
                    dp[i][j] = True
                    res += 1

        return res
```

**Idea:** `dp[i][j]` is true when the ends match and the inside `dp[i+1][j-1]` is a palindrome (or the length is ≤ 3). Fill `i` from the right so the inside is ready. O(n²) time and space. Expand-around-center gives O(1) space.

##### ✅ Encode and Decode Strings

Encode a list of strings into one string and decode it back. · [LeetCode](https://leetcode.com/problems/encode-and-decode-strings/)

```python
class Solution:
    def encode(self, strs: List[str]) -> str:
        return  "".join(f"{len(s)}#{s}" for s in strs)

    def decode(self, s: str) -> List[str]:
        i = 0
        res = []
        while i < len(s):
            j = s.find("#", i)
            length = int(s[i:j])
            i = j+1
            j = i + length
            res.append(s[i:j])
            i = j

        return res
```

**Idea:** Length-prefix each string: `len#text`. The decoder reads digits up to `#`, then exactly `len` characters, so `#` inside the text is safe. O(total length).

**To solve:**

- ⬜ [Reverse Words in a String](https://leetcode.com/problems/reverse-words-in-a-string/) — reverse the word order; collapse extra spaces
- ⬜ [Is Subsequence](https://leetcode.com/problems/is-subsequence/) — walk `t`; advance a pointer in `s` on every match
- ⬜ [Reverse Vowels of a String](https://leetcode.com/problems/reverse-vowels-of-a-string/) — two pointers skip non-vowels, swap the vowels
- ⬜ [String Compression](https://leetcode.com/problems/string-compression/) — read pointer scans each run, write pointer writes the char plus the count digits


## Hashing

A hashmap turns "have I seen this?" / "how many of this?" / "where was this?" from an O(n) scan into an O(1) lookup. Container mechanics (`dict`/`set`/`Counter`, why O(1), collision handling) live in [python.md](python.md#dictionary) — this section is just the array/string problems built on top of it. (Anagram grouping, canonical keys, and sliding-window+`Counter` problems are already covered in [Strings](#strings) above.)

### Value → index / seen-before map

```python
def two_sum(nums, target):                # value -> index, one pass
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen:
            return [seen[target - x], i]
        seen[x] = i
```

### Set for membership / dedup

```python
def longest_consecutive(nums):             # only start counting at run heads
    s = set(nums)
    best = 0
    for x in s:
        if x - 1 not in s:                 # x is the start of a run
            y = x
            while y + 1 in s: y += 1
            best = max(best, y - x + 1)
    return best
```

### Questions

##### ✅ ⭐ Two Sum

Indices of the two numbers that add up to `target`. · [LeetCode](https://leetcode.com/problems/two-sum/)

```python
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        hashmap = {}
        for idx, num in enumerate(nums):
            if (target-num) in hashmap:
                return [hashmap[target-num], idx]
            hashmap[num] = idx
```

**Idea:** One pass: before storing `num`, check whether its complement `target - num` is already in the map. O(n) time and space.

##### ✅ Contains Duplicate

Does any value appear twice? · [LeetCode](https://leetcode.com/problems/contains-duplicate/)

```python
class Solution:
    def hasDuplicate(self, nums: List[int]) -> bool:
        seen =  set()
        for num in nums:
            if num in seen:
                return True
            seen.add(num)
        return False
```

**Idea:** Set of values seen so far. O(n) time and space. One-liner: `len(set(nums)) < len(nums)`.

##### ✅ ⭐ Longest Consecutive Sequence

Length of the longest run of consecutive integers, in O(n). · [LeetCode](https://leetcode.com/problems/longest-consecutive-sequence/)

*Approach 1: sort — O(n log n)*

```python
class Solution:
    def longestConsecutive(self, nums: List[int]) -> int:
        if not nums:
            return 0
        nums.sort()
        count = 1
        res = 1
        for i in range(1, len(nums)):
            if nums[i-1]+1 == nums[i]:
                count +=1
            elif nums[i-1] == nums[i]:
                continue
            else:
                count = 1
            res = max(res, count)

        return res
```

*Approach 2: set — O(n)*

```python
class Solution:
    def longestConsecutive(self, nums: List[int]) -> int:
        seen = set(nums)
        res = 0
        for num in seen:                 # the set, not nums: duplicates would re-walk runs
            count = 0
            if num + 1 not in seen:
                while num in seen:
                    count += 1
                    num -= 1
            res = max(res, count)
        return res
```

**Idea:** Only count from the end of a run (`num + 1` not in the set) and walk downward. Each number is walked once in total, so the set version is O(n).

**To solve:**

- ⬜ [Find the Difference of Two Arrays](https://leetcode.com/problems/find-the-difference-of-two-arrays/) — set difference both ways
- ⬜ [Equal Row and Column Pairs](https://leetcode.com/problems/equal-row-and-column-pairs/) — count rows as tuples, then look up each column tuple

- ✅ **Top K Frequent Elements**: see [Pattern 1: Top-K](linkedlist-trees-tries.md#pattern-1-top-k)

### Quick reference

| Pattern              | When                                       | Complexity   |
|----------------------|--------------------------------------------|--------------|
| Prefix sum           | Many range-sum queries                     | Build O(n), query O(1) |
| Two pointers         | Sorted array, pair/triple sum, in-place    | O(n)         |
| Fixed window         | "Subarray of size k with..."               | O(n)         |
| Variable window      | "Longest/shortest subarray with condition" | O(n)         |
| Kadane               | Max/min contiguous subarray                | O(n)         |
| Char counting        | Anagrams, freq — `Counter` or `[0]*26`     | O(n)         |
| Rolling hash         | Substring search / dup detection           | O(n)         |
| Expand from center   | Longest palindromic substring              | O(n²)        |
| Hashmap / set lookup | "Seen before?" / "complement exists?"      | O(n)         |


## Sorting

Ordering the input turns a lot of problems into a scan or a two-pointer walk. Three flavors below: the built-in comparison sort, a non-comparison sort for small integer ranges, and the two classic divide-and-conquer sorts — quickselect rides along with Quick Sort since it's the same partition step, just recursing into one side instead of both.

### Built-in

`nums.sort()` (Timsort) — O(n log n), stable, in-place.

### Counting sort — O(n + k)

When values are small ints in `[0, k]`. Stable, non-comparison.

```python
def counting_sort(nums, k):
    count = [0] * (k + 1)
    for x in nums: count[x] += 1
    out = []
    for v, c in enumerate(count):
        out.extend([v] * c)
    return out
```

#### Problems

- ↪ **Merge Intervals, Insert Interval, Non-overlapping Intervals**: see [Pattern 1: Interval Scheduling](dp.md#pattern-1-interval-scheduling)
- ✅ **Meeting Rooms II**: see [Pattern 2: Sweep Line Algorithm](dp.md#pattern-2-sweep-line-algorithm)

### Merge Sort

`O(n log n)` time, stable, `O(n)` space. Split in half, sort each half, merge.

```python
def merge_sort(nums):
    if len(nums) <= 1:
        return nums
    mid = len(nums) // 2
    left  = merge_sort(nums[:mid])
    right = merge_sort(nums[mid:])
    return merge(left, right)

def merge(a, b):
    out, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            out.append(a[i]); i += 1
        else:
            out.append(b[j]); j += 1
    out.extend(a[i:]); out.extend(b[j:])
    return out
```

Prefer it when stability matters, for linked lists, or external sorts.

### Quick Sort

`O(n log n)` average, `O(n²)` worst, in-place. Pick a pivot, partition around it, recurse on both sides.

```python
def quick_sort(nums, lo=0, hi=None):
    if hi is None:
        hi = len(nums) - 1
    if lo >= hi:
        return
    p = partition(nums, lo, hi)
    quick_sort(nums, lo, p - 1)
    quick_sort(nums, p + 1, hi)

def partition(nums, lo, hi):          # Lomuto: pivot = last element
    pivot = nums[hi]
    i = lo
    for j in range(lo, hi):
        if nums[j] <= pivot:
            nums[i], nums[j] = nums[j], nums[i]
            i += 1
    nums[i], nums[hi] = nums[hi], nums[i]
    return i
```

Avoid the `O(n²)` worst case by randomizing the pivot or using median-of-three.

### Quickselect

`O(n)` average. Find the k-th smallest without fully sorting — partition, then recurse into **one** side only.

```python
def quickselect(nums, k):             # k is 0-indexed
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        p = partition(nums, lo, hi)
        if p == k:
            return nums[p]
        if p < k:
            lo = p + 1
        else:
            hi = p - 1
```

> **Count inversions** is a merge-sort variant: while merging, each element taken from the right half forms an inversion with every element still left in the left half.

#### Problems

**To solve:**

- ⬜ ⭐ [Kth Largest Element in an Array](https://leetcode.com/problems/kth-largest-element-in-an-array/) — quickselect O(n) average, or a size-k min-heap O(n log k)

- ↪ **Maximum Subarray**: see [Pattern 4: Kadane's Algorithm](#pattern-4-kadanes-algorithm) (divide-and-conquer version)
- ↪ **Merge k Sorted Lists**: see [Singly Linked List](linkedlist-trees-tries.md#singly-linked-list)


## Stacks

**LIFO** — use a plain `list`. This section has two parts: the **basic implementations / use cases**, and the **monotonic** variant that shows up for next-greater / previous-smaller queries.

### Stack (LIFO)

Push / pop / peek in O(1) — in Python just use a `list`.

```python
st = []
st.append(x)      # push
st.pop()          # pop top   — both O(1)
st[-1]            # peek
while st: ...     # empty check
```

### Matching Pairs

Stack tracks "what we expect to see next." Push openers, pop on closers and check.

```python
def is_valid(s):
    stack = []
    pairs = {')': '(', ']': '[', '}': '{'}
    for ch in s:
        if ch in pairs:                          # closer
            if not stack or stack.pop() != pairs[ch]:
                return False
        else:
            stack.append(ch)
    return not stack
```

#### Problems

##### ✅ ⭐ Valid Parentheses

Are the brackets balanced and correctly nested? · [LeetCode](https://leetcode.com/problems/valid-parentheses/)

```python
class Solution:
    def isValid(self, s: str) -> bool:
        st=[]
        for i in s:
            if i in ('{','[','('):
                st.append(i)
            else:
                if  st and ((st[-1] == '{' and i == '}') or (st[-1] == '[' and i == ']') or (st[-1] == '(' and i == ')')):
                    elem = st.pop()
                else:
                    return False

        return True if not st else False
```

**Idea:** Push openers; a closer must match the top of the stack. Valid if the stack ends empty. O(n). A `{')': '(', ...}` map shortens the matching check.

**To solve:**

- ⬜ [Removing Stars From a String](https://leetcode.com/problems/removing-stars-from-a-string/) — push letters, pop on `*`
- ⬜ [Asteroid Collision](https://leetcode.com/problems/asteroid-collision/) — stack of survivors; a left-mover pops smaller right-movers off the top

### Expression Evaluation

**Postfix (RPN)** — straightforward stack eval:

```python
def eval_rpn(tokens):
    stack = []
    ops = {'+': lambda a,b:a+b, '-': lambda a,b:a-b,
           '*': lambda a,b:a*b, '/': lambda a,b:int(a/b)}
    for t in tokens:
        if t in ops:
            b, a = stack.pop(), stack.pop()
            stack.append(ops[t](a, b))
        else:
            stack.append(int(t))
    return stack[0]
```

**Infix with `+ -` and parentheses (Basic Calculator)** — one stack saves (result, sign) at each `(`. (For `* /` without parentheses, Basic Calculator II, keep a stack of terms and apply `*`/`/` to the top immediately.)

```python
def calculate(s):
    stack, num, sign, res = [], 0, 1, 0
    for ch in s + '+':
        if ch.isdigit():
            num = num*10 + int(ch)
        elif ch in '+-':
            res += sign * num
            sign, num = (1 if ch == '+' else -1), 0
        elif ch == '(':
            stack.append(res); stack.append(sign)
            res, sign = 0, 1
        elif ch == ')':
            res += sign * num
            num = 0
            res *= stack.pop()                   # sign
            res += stack.pop()                   # previous result
    return res + sign * num
```

#### Problems

**To solve:**

- ⬜ [Decode String](https://leetcode.com/problems/decode-string/) — stack of (prev_string, repeat)

### Stack as Recursion Substitute

Iterative DFS. Push the root; while stack: pop, process, push children.

```python
def dfs_iter(root):
    if not root: return
    stack = [root]
    while stack:
        node = stack.pop()
        visit(node)
        if node.right: stack.append(node.right)
        if node.left:  stack.append(node.left)
```

Your recursive versions of the three traversals are in [Traversals](linkedlist-trees-tries.md#traversals).

### Min Stack — O(1) min

Store `(value, current_min)` pairs so the running minimum is always one peek away.

```python
class MinStack:
    def __init__(self):
        self.stack = []                           # (val, min_so_far)
    def push(self, x):
        cur_min = x if not self.stack else min(x, self.stack[-1][1])
        self.stack.append((x, cur_min))
    def pop(self):    self.stack.pop()
    def top(self):    return self.stack[-1][0]
    def getMin(self): return self.stack[-1][1]
```

### Monotonic Stack — Next Greater / Smaller

A stack whose values stay in monotonic order. When a new element breaks the order, **pop everything that violates it** — those popped elements just "found" their answer.

**Use it when** you hear "for each element, find the next / previous element that is greater / smaller."

```
push x:
  while stack.top violates monotonicity vs x:
      record answer for stack.pop()
  stack.push(x)
```

#### Example: Next Greater Element

For each `nums[i]`, find the next index `j > i` with `nums[j] > nums[i]`, else `-1`. Maintain a **decreasing** stack of indices (top = smallest still waiting).

```python
def next_greater(nums):
    n = len(nums)
    ans = [-1] * n
    stack = []                                   # indices, values decreasing
    for i, x in enumerate(nums):
        while stack and nums[stack[-1]] < x:
            ans[stack.pop()] = x
        stack.append(i)
    return ans
```

```
nums = [2, 1, 2, 4, 3]

i=0 push 0           stack=[0]   values=[2]
i=1 push 1           stack=[0,1] values=[2,1]
i=2 pop 1 → ans[1]=2 ; push 2                       stack=[0,2] values=[2,2]
i=3 pop 2 → ans[2]=4 ; pop 0 → ans[0]=4 ; push 3    stack=[3]
i=4 push 4                                          stack=[3,4]

ans = [4, 2, 4, -1, -1]
```

**Circular variant** — for "next greater in a circular array," iterate `2n` times and use `i % n`:

```python
for i in range(2*n):
    x = nums[i % n]
    while stack and nums[stack[-1]] < x:
        ans[stack.pop()] = x
    if i < n: stack.append(i)
```

#### Example: Largest Rectangle in Histogram

Maintain an **increasing** stack of indices; when a shorter bar arrives, pop and measure the rectangle each popped bar can form.

```
heights = [2, 1, 5, 6, 2, 3]

           ┌──┐
           │6 │
        ┌──┤  │
        │5 │  │
        │  │  │      ┌──┐
   ┌──┐ │  │  │ ┌──┐ │3 │
   │2 │ │  │  │ │2 │ │  │
   │  │1│  │  │ │  │ │  │
   └──┴─┴──┴──┴─┴──┴─┴──┘

max area = 10  (bars 5, 6 → height 5 × width 2)
```

```python
def largest_rectangle(heights):
    stack = []                                   # indices, heights increasing
    heights.append(0)                            # sentinel flushes the stack
    best = 0
    for i, h in enumerate(heights):
        while stack and heights[stack[-1]] > h:
            top = stack.pop()
            left = stack[-1] if stack else -1
            width = i - left - 1
            best = max(best, heights[top] * width)
        stack.append(i)
    heights.pop()                                # restore
    return best
```

#### Problems

**To solve:**

- ⬜ ⭐ [Daily Temperatures](https://leetcode.com/problems/daily-temperatures/) — days to wait until a warmer temperature
- ⬜ [Online Stock Span](https://leetcode.com/problems/online-stock-span/) — consecutive days up to today with price ≤ today's


## Queues

**FIFO** — use `collections.deque`. Same two-part split as Stacks: basic implementations / use cases, then the **monotonic deque** variant for sliding-window extremes.

### Queue (FIFO)

Enqueue at the back, dequeue at the front — use `collections.deque` (O(1) at both ends; `list.pop(0)` is O(n)).

```python
from collections import deque
q = deque()
q.append(x)          # enqueue        O(1)
q.popleft()          # dequeue         O(1)
q.appendleft(x)      # push front      O(1)  (deque-only)
q.pop()              # pop back        O(1)  (deque-only)
```

#### Problems

##### ✅ Number of Recent Calls

Count the pings in the last 3000 ms, including the current one (`t` is strictly increasing). · [LeetCode](https://leetcode.com/problems/number-of-recent-calls/)

```python
class RecentCounter:
    def __init__(self):
        self.q = deque()

    def ping(self, t: int) -> int:
        self.q.append(t)
        while self.q[0] < t - 3000:
            self.q.popleft()
        return len(self.q)
```

**Idea:** Times arrive in increasing order, so old pings leave from the front. Each ping is pushed and popped once: amortized O(1) per call, O(3000) space at most.

**To solve:**

- ⬜ [Dota2 Senate](https://leetcode.com/problems/dota2-senate/) — one queue of indices per party; the earlier senator bans the other and re-queues at `i + n`

### BFS

Level-by-level traversal of a tree or graph — the classic shortest-path-by-edges algorithm on unweighted graphs.

```python
def bfs(start):
    q = deque([start])
    seen = {start}
    while q:
        node = q.popleft()
        for nei in neighbors(node):
            if nei not in seen:
                seen.add(nei)
                q.append(nei)
```

> BFS problem sets live where they're used: grids / graphs in [Graphs](graphs.md#graphs-1), level-order in [Trees and BSTs](linkedlist-trees-tries.md#trees-and-bsts).

### Circular Queue / Ring Buffer

Fixed-capacity queue using an array + a head index and a size.

```python
class MyCircularQueue:
    def __init__(self, k):
        self.buf = [0] * k
        self.head = 0
        self.size = 0
        self.cap = k

    def enQueue(self, x):
        if self.size == self.cap: return False
        tail = (self.head + self.size) % self.cap
        self.buf[tail] = x
        self.size += 1
        return True

    def deQueue(self):
        if self.size == 0: return False
        self.head = (self.head + 1) % self.cap
        self.size -= 1
        return True

    def Front(self): return -1 if self.size == 0 else self.buf[self.head]
    def Rear(self):  return -1 if self.size == 0 else self.buf[(self.head + self.size - 1) % self.cap]
    def isEmpty(self): return self.size == 0
    def isFull(self):  return self.size == self.cap
```

### Queue from Two Stacks (and vice versa)

**Queue using two stacks** — `in_stack` for pushes; `out_stack` for pops (when empty, pour `in_stack` into it, reversing order). Amortized O(1).

```python
class MyQueue:
    def __init__(self):
        self.in_s, self.out_s = [], []

    def push(self, x):
        self.in_s.append(x)

    def _shift(self):
        if not self.out_s:
            while self.in_s:
                self.out_s.append(self.in_s.pop())

    def pop(self):
        self._shift()
        return self.out_s.pop()

    def peek(self):
        self._shift()
        return self.out_s[-1]

    def empty(self):
        return not self.in_s and not self.out_s
```

**Stack using two queues** — push: enqueue to the empty `q2`, move everything from `q1` into `q2`, then swap `q1, q2`. Now `q1` front = stack top.

### Monotonic Deque — Sliding Window Max/Min

A deque kept monotonically increasing or decreasing. The front holds the answer for the current window in O(1).

**Use it when** you hear "sliding window of size k, return the max/min in each window" — O(n) total.

Maintain a **decreasing** deque of **indices**. For each new `i`:

1. Pop from back while `nums[back] <= nums[i]` (dominated — useless).
2. Append `i`.
3. Pop from front if it fell out of the window (`front <= i - k`).
4. Front of the deque is the current window max.

```python
def max_sliding_window(nums, k):
    q = deque()                                  # indices, nums[q] decreasing
    out = []
    for i, x in enumerate(nums):
        while q and nums[q[-1]] <= x:
            q.pop()
        q.append(i)
        if q[0] <= i - k:
            q.popleft()
        if i >= k - 1:
            out.append(nums[q[0]])
    return out
```

```
nums = [1, 3, -1, -3, 5, 3, 6, 7], k = 3

i=0 deque=[0]
i=1 pop 0 (1<3), deque=[1]                 — window not full
i=2 deque=[1,2]                            window=[1,3,-1] max=3
i=3 deque=[1,2,3]                          window=[3,-1,-3] max=3
i=4 pop 3,2,1 all ≤ 5, deque=[4]           window=[-1,-3,5] max=5
i=5 deque=[4,5]                            window=[-3,5,3] max=5
i=6 pop 5,4 (≤ 6), deque=[6]               window=[5,3,6] max=6
i=7 deque=[6,7]                            window=[3,6,7] max=7

out = [3, 3, 5, 5, 6, 7]
```

For the **minimum**, flip it: keep the deque **increasing** — pop from back while `nums[back] >= nums[i]`.
