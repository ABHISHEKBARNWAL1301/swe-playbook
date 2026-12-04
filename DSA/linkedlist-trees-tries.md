# Linked lists, trees, tries and heaps

Linked lists, trees and BSTs, tries, and heaps.

## Contents

- [Linked lists](#linked-lists)
  - [Singly Linked List](#singly-linked-list)
  - [Doubly Linked List](#doubly-linked-list)
- [Trees and BSTs](#trees-and-bsts)
  - [Traversals](#traversals)
  - [BST](#bst)
  - [Advanced Concepts](#advanced-concepts)
- [Trie](#trie)
  - [Properties](#properties)
  - [Node](#node)
  - [Trie with CRUD](#trie-with-crud)
  - [Usage](#usage)
  - [Common problems](#common-problems)
- [Heaps](#heaps)
  - [Heaps in Python](#heaps-in-python)
  - [Core operations (implemented from scratch)](#core-operations-implemented-from-scratch)
  - [Pattern 1: Top-K](#pattern-1-top-k)
  - [Pattern 2: Two Heaps](#pattern-2-two-heaps)
  - [Pitfalls](#pitfalls)

---

## Linked lists

Each node holds a value and a pointer to the next. No random access — every position needs a walk from `head`. O(1) insert/delete next to a node you already hold (no shifting); deleting a given node itself needs its predecessor, which is O(1) only in a doubly linked list. Index lookup is O(n).

```python
class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next
```

### Singly Linked List

One `next` pointer per node. Every technique below is a variation on three core moves.

#### Core operations

```python
# traverse
node = head
while node:
    node = node.next

# insert `new` after `prev`
new.next  = prev.next
prev.next = new

# delete the node after `prev`
prev.next = prev.next.next
```

#### Dummy Head (Sentinel)

Add a fake node before `head`. Eliminates "what if I delete the head?" / "what if the list is empty?" edge cases.

```python
dummy = ListNode(0, head)
prev = dummy
# ... mutate ...
return dummy.next
```

Use it for: remove nth from end, partition, merge, deletion.

#### Fast / Slow Pointers

`slow` moves 1 step, `fast` moves 2.

| Need              | Trick                                             |
|-------------------|---------------------------------------------------|
| Middle of list    | When `fast` hits end, `slow` is at middle         |
| Detect cycle      | If they meet, there's a cycle (Floyd's)           |
| Find cycle entry  | After meeting, reset one to head; move both by 1  |
| nth from end      | Move `fast` n steps first, then advance both      |

```
                ┌───────────────┐
                ▼               │
 head → a → b → c → d → e → f → g (cycle back to c)

slow and fast meet inside the cycle → cycle exists.
Reset slow to head; move both 1 step → they meet at cycle entry.
```

```python
def detect_cycle(head):                          # Floyd's — returns cycle entry
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            slow = head
            while slow is not fast:
                slow = slow.next
                fast = fast.next
            return slow
    return None

def middle(head):
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
    return slow

def remove_nth(head, n):
    dummy = ListNode(0, head)
    slow = fast = dummy
    for _ in range(n): fast = fast.next
    while fast.next:
        slow = slow.next
        fast = fast.next
    slow.next = slow.next.next
    return dummy.next
```

#### Reverse

Walk the list, flipping each node's `next` to point at the previous one.

```python
def reverse(head):                               # iterative
    prev, cur = None, head
    while cur:
        nxt = cur.next
        cur.next = prev
        prev, cur = cur, nxt
    return prev
```

```
prev = None, cur = 1 → 2 → 3 → 4
after one step:  1 → None  ,  cur = 2 → 3 → 4
after two:       2 → 1 → None ,  cur = 3 → 4
final:           4 → 3 → 2 → 1 → None
```

```python
def reverse_rec(head):                           # recursive
    if not head or not head.next: return head
    new_head = reverse_rec(head.next)
    head.next.next = head
    head.next = None
    return new_head

def reverse_between(head, l, r):                 # reverse sublist [l, r]
    dummy = ListNode(0, head)
    prev = dummy
    for _ in range(l - 1): prev = prev.next
    cur = prev.next
    for _ in range(r - l):                        # move next-pointer in front
        nxt = cur.next
        cur.next = nxt.next
        nxt.next = prev.next
        prev.next = nxt
    return dummy.next

def reverse_k_group(head, k):                    # reverse in groups of k
    node = head
    for _ in range(k):                            # check k nodes ahead
        if not node: return head
        node = node.next
    prev, cur = None, head
    for _ in range(k):
        nxt = cur.next; cur.next = prev
        prev, cur = cur, nxt
    head.next = reverse_k_group(cur, k)
    return prev
```

#### Merge

```python
def merge_two(a, b):                             # two sorted lists
    dummy = ListNode(0)
    tail = dummy
    while a and b:
        if a.val <= b.val:
            tail.next = a; a = a.next
        else:
            tail.next = b; b = b.next
        tail = tail.next
    tail.next = a or b
    return dummy.next
```

For **k sorted lists**: divide-and-conquer pairwise merge, or a min-heap of the heads — both O(N log k). See [Heaps](#heaps).

#### Reorder / Partition

**Reorder List** (`L0 → Ln → L1 → Ln-1 → …`): find middle → reverse second half → interleave.

```python
def reorder(head):
    if not head or not head.next: return
    slow = fast = head                            # 1. middle
    while fast.next and fast.next.next:
        slow = slow.next; fast = fast.next.next
    prev, cur = None, slow.next                    # 2. reverse second half
    slow.next = None
    while cur:
        nxt = cur.next; cur.next = prev
        prev, cur = cur, nxt
    a, b = head, prev                              # 3. interleave
    while b:
        a_next, b_next = a.next, b.next
        a.next = b; b.next = a_next
        a, b = a_next, b_next
```

**Partition** around `x`: build two dummy lists (less / greater-eq), then stitch.

```python
def partition(head, x):
    less, greater = ListNode(0), ListNode(0)
    lt, gt = less, greater
    while head:
        if head.val < x:
            lt.next = head; lt = lt.next
        else:
            gt.next = head; gt = gt.next
        head = head.next
    gt.next = None                                # terminate the tail
    lt.next = greater.next                        # stitch less → greater
    return less.next
```

#### Intersection of Two Lists

Two pointers, each walks its own list then swaps to the other. They meet at the intersection (or at `None`) after at most `len(a) + len(b)` steps.

```python
def intersection(a, b):
    pa, pb = a, b
    while pa is not pb:
        pa = pa.next if pa else b
        pb = pb.next if pb else a
    return pa
```

#### Deep Copy with Random Pointer

Node has `next` **and** `random`. Interleave clones into the original list so each clone's `random` is reachable as `orig.random.next` — O(1) extra space.

```python
def copy_random(head):
    if not head: return None
    cur = head                                   # 1. A → A' → B → B' → ...
    while cur:
        cur.next = Node(cur.val, cur.next)
        cur = cur.next.next
    cur = head                                   # 2. set clone.random
    while cur:
        if cur.random:
            cur.next.random = cur.random.next
        cur = cur.next.next
    cur, clone_head = head, head.next            # 3. unweave
    while cur:
        clone = cur.next
        cur.next = clone.next
        clone.next = clone.next.next if clone.next else None
        cur = cur.next
    return clone_head
```

#### Problems

**Reverse**

##### ✅ ⭐ Reverse Linked List

Reverse a singly linked list. · [LeetCode](https://leetcode.com/problems/reverse-linked-list/)

```python
class Solution:
    def reverseList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        prev, nxt = None, None
        while head:
            nxt = head.next
            head.next = prev
            prev = head
            head = nxt

        return prev
```

**Idea:** Walk once, pointing each node back at `prev`. Save `next` before you overwrite it. O(n) time, O(1) space.

**Fast / slow pointers**

##### ✅ ⭐ Linked List Cycle

Does the list have a cycle? · [LeetCode](https://leetcode.com/problems/linked-list-cycle/)

*Approach 1: visited set — O(n) space*

```python
class Solution:
    def hasCycle(self, head: Optional[ListNode]) -> bool:
        seen = set()
        while head and head not in seen:
            seen.add(head)
            head = head.next

        return True if head in seen else False
```

*Approach 2: Floyd's fast/slow — O(1) space*

```python
class Solution:
    def hasCycle(self, head: Optional[ListNode]) -> bool:
        slow, fast = head, head
        while fast and fast.next:
            fast = fast.next.next
            slow = slow.next

            if slow == fast:
                return True

        return False
```

**Idea:** If there's a loop, the fast pointer laps the slow one and they meet; otherwise fast hits `None`. O(n).

**Merge**

##### ✅ ⭐ Merge Two Sorted Lists

Merge two sorted lists into one. · [LeetCode](https://leetcode.com/problems/merge-two-sorted-lists/)

```python
class Solution:
    def mergeTwoLists(self, list1: Optional[ListNode], list2: Optional[ListNode]) -> Optional[ListNode]:
        head = curr = ListNode()

        while list1 and list2:
            if list1.val <= list2.val:
                curr.next = list1
                list1 = list1.next
            else:
                curr.next = list2
                list2 = list2.next

            curr = curr.next

        curr.next = list1 or list2

        return head.next
```

**Idea:** Dummy head, splice the smaller node each step, then attach whatever is left (`list1 or list2`). O(n + m) time, O(1) space.

##### ✅ ⭐ Merge k Sorted Lists

Merge `k` sorted lists into one. · [LeetCode](https://leetcode.com/problems/merge-k-sorted-lists/)

```python
class Solution:
    def mergeKLists(self, lists: List[Optional[ListNode]]) -> Optional[ListNode]:
        nodes = []
        for ls in lists:
            while ls:
                nodes.append(ls.val)
                ls = ls.next

        nodes.sort()
        curr = res =  ListNode(0)
        for node in nodes:
            curr.next = ListNode(node)
            curr = curr.next

        return res.next
```

**Idea:** Collect every value, sort, rebuild. O(N log N) time, O(N) space for N total nodes. The expected answer is a min-heap of the `k` heads (O(N log k), see the K-way merge in [Top-K](#pattern-1-top-k)) or pairwise merging.

**Reorder / partition**

##### ✅ Reorder List

Reorder to L0 → Ln → L1 → Ln-1 → …, in place. · [LeetCode](https://leetcode.com/problems/reorder-list/)

```python
class Solution:
    def reorderList(self, head: Optional[ListNode]) -> None:
        arr = []
        curr = head
        while curr:
            arr.append(curr)
            curr = curr.next

        i, j = 0, len(arr)-1
        while i < j:
            arr[i].next = arr[j]
            i += 1
            if i >= j:
                break
            arr[j].next = arr[i]
            j -=1

        arr[i].next = None
```

**Idea:** Put the nodes in an array, then relink with two pointers from both ends. O(n) time, O(n) space. O(1)-space version: find the middle, reverse the second half, merge the two halves alternately.

**To solve:**

- ⬜ [Remove Nth Node From End of List](https://leetcode.com/problems/remove-nth-node-from-end-of-list/) — move fast n steps first, then both
- ⬜ [Odd Even Linked List](https://leetcode.com/problems/odd-even-linked-list/) — odd-indexed nodes first, then even-indexed
- ⬜ [Delete the Middle Node of a Linked List](https://leetcode.com/problems/delete-the-middle-node-of-a-linked-list/) — slow/fast with fast starting two ahead, so slow stops just before the middle; single node → `None`
- ⬜ [Maximum Twin Sum of a Linked List](https://leetcode.com/problems/maximum-twin-sum-of-a-linked-list/) — find the middle, reverse the second half, walk both halves summing pairs

### Doubly Linked List

Each node carries **two** pointers, `prev` and `next`. That buys two things a singly list can't do:

- **O(1) delete given only the node** — a singly list needs the predecessor; here `node.prev` is right there.
- **Bidirectional traversal** — walk forward or backward.

The cost is an extra pointer per node. Pair it with **sentinel head/tail** nodes and every insert/delete becomes branch-free (no null checks at the ends).

```python
class DNode:
    def __init__(self, val=0):
        self.val = val
        self.prev = self.next = None

class DoublyLinkedList:
    def __init__(self):
        self.head = DNode()                       # sentinels — never removed
        self.tail = DNode()
        self.head.next = self.tail
        self.tail.prev = self.head

    def _link(self, node, after):                 # insert `node` right after `after`
        nxt = after.next
        after.next = node; node.prev = after
        node.next = nxt;   nxt.prev = node

    def push_front(self, val):                    # O(1)
        self._link(DNode(val), self.head)

    def push_back(self, val):                     # O(1)
        self._link(DNode(val), self.tail.prev)

    def remove(self, node):                       # O(1) unlink, given the node
        node.prev.next = node.next
        node.next.prev = node.prev
```

**Where it's used:** the O(1) "move a node to the front / evict from the back" combo is exactly what an [LRU cache](../Design/lld-problems.md#problem-lru-cache-and-lfu-cache-with-ttl) (hashmap + DLL) needs. Deques, browser history, and Python's own `collections.OrderedDict` are built on the same idea.


## Trees and BSTs

A tree is a connected acyclic graph with `n` nodes and `n-1` edges. A **binary tree** has at most 2 children per node. A **BST** maintains: every value in a node's left subtree < node.val < every value in its right subtree (checking only parent and children isn't enough).

```python
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right
```

### Traversals

```
        1
       / \
      2   3
     / \   \
    4   5   6

Pre-order  (root, L, R):  1 2 4 5 3 6
In-order   (L, root, R):  4 2 5 1 3 6     ← BST gives sorted output
Post-order (L, R, root):  4 5 2 6 3 1
Level-order (BFS)      :  1 2 3 4 5 6
```

#### BFS (level-order)

A queue processes the tree level by level. Snapshot `len(q)` at the start of each level to group nodes.

```python
from collections import deque

def level_order(root):
    if not root: return []
    q, out = deque([root]), []
    while q:
        level = []
        for _ in range(len(q)):
            n = q.popleft()
            level.append(n.val)
            if n.left:  q.append(n.left)
            if n.right: q.append(n.right)
        out.append(level)
    return out
```

#### DFS (pre / in / post order)

```python
def inorder(node, out):                          # recursive — swap the order for pre/post
    if not node: return
    inorder(node.left, out)
    out.append(node.val)
    inorder(node.right, out)
```

```python
def inorder_iter(root):                          # iterative inorder — explicit stack
    stack, out, node = [], [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        out.append(node.val)
        node = node.right
    return out

def preorder_iter(root):                         # iterative preorder
    if not root: return []
    stack, out = [root], []
    while stack:
        node = stack.pop()
        out.append(node.val)
        if node.right: stack.append(node.right)  # right first → left pops first
        if node.left:  stack.append(node.left)
    return out
```

- **Postorder (iterative):** run preorder pushing left before right, then reverse the output.
- **Morris traversal — O(1) space:** thread each leaf's null-right pointer to its in-order successor. Rarely required.

#### Operations (height, diameter, path sum)

Two DFS styles cover almost every tree computation:

**Return-style** — each node returns info upward (height, sum, "is balanced").

```python
def max_depth(root):
    if not root: return 0
    return 1 + max(max_depth(root.left), max_depth(root.right))
```

**Diameter** — longest path through a node = `leftHeight + rightHeight`; track a global max while computing heights.

```python
def diameter(root):
    best = [0]
    def height(node):
        if not node: return 0
        l, r = height(node.left), height(node.right)
        best[0] = max(best[0], l + r)
        return 1 + max(l, r)
    height(root)
    return best[0]
```

**Accumulator-style** — pass state *down* the path (running sum, depth, path so far).

```python
def has_path_sum(root, target):
    if not root: return False
    if not root.left and not root.right:
        return root.val == target
    rest = target - root.val
    return has_path_sum(root.left, rest) or has_path_sum(root.right, rest)
```

#### Problems

**Height and shape**

##### ✅ Maximum Depth of Binary Tree

Number of nodes on the longest root-to-leaf path. · [LeetCode](https://leetcode.com/problems/maximum-depth-of-binary-tree/)

```python
class Solution:
    def maxDepth(self, root: Optional[TreeNode]) -> int:
        if root:
            return 1 + max(self.maxDepth(root.left), self.maxDepth(root.right))
        return 0
```

**Idea:** `1 + max(left, right)`, with an empty tree = 0. O(n).

##### ✅ ⭐ Invert Binary Tree

Mirror the tree. · [LeetCode](https://leetcode.com/problems/invert-binary-tree/)

```python
class Solution:
    def invertTree(self, root: Optional[TreeNode]) -> Optional[TreeNode]:
        if root:
            root.right, root.left = root.left, root.right
            self.invertTree(root.left)
            self.invertTree(root.right)

        return root
```

**Idea:** Swap the children, then invert each subtree. O(n).

**Comparing trees**

##### ✅ Same Tree

Are two trees identical? · [LeetCode](https://leetcode.com/problems/same-tree/)

```python
class Solution:
    def isSameTree(self, p: Optional[TreeNode], q: Optional[TreeNode]) -> bool:
        if p and q:
            return p.val == q.val and self.isSameTree(p.left, q.left) and self.isSameTree(p.right, q.right)
        elif p is None and q is None:
            return True
        return False
```

**Idea:** Both empty → true; one empty → false; otherwise values match and both subtrees match. O(n).

**To solve:**

- ⬜ ⭐ [Binary Tree Level Order Traversal](https://leetcode.com/problems/binary-tree-level-order-traversal/) — BFS; process `len(queue)` nodes per level
- ⬜ [Binary Tree Right Side View](https://leetcode.com/problems/binary-tree-right-side-view/) — last node of each level
- ⬜ [Subtree of Another Tree](https://leetcode.com/problems/subtree-of-another-tree/) — Same Tree at every node
- ⬜ [Path Sum III](https://leetcode.com/problems/path-sum-iii/) — prefix-sum hashmap, same as Subarray Sum Equals K
- ⬜ [Count Good Nodes in Binary Tree](https://leetcode.com/problems/count-good-nodes-in-binary-tree/) — pass the max so far down
- ⬜ [Leaf-Similar Trees](https://leetcode.com/problems/leaf-similar-trees/) — DFS each tree collecting leaves left to right, compare the two lists
- ⬜ [Maximum Level Sum of a Binary Tree](https://leetcode.com/problems/maximum-level-sum-of-a-binary-tree/) — BFS, sum each level, keep the smallest level with the max sum

### BST

In-order traversal of a BST is strictly increasing — that ordering is what makes search/insert/delete O(h).

#### Search

```python
def bst_search(root, target):
    while root and root.val != target:
        root = root.left if target < root.val else root.right
    return root
```

#### Insert

```python
def bst_insert(root, val):
    if not root: return TreeNode(val)
    if val < root.val: root.left  = bst_insert(root.left, val)
    else:              root.right = bst_insert(root.right, val)
    return root
```

#### Delete

Three cases for the node to remove:

1. **No children** → return `None`.
2. **One child** → return that child.
3. **Two children** → replace with in-order successor (smallest in right subtree), then delete the successor.

```python
def bst_delete(root, key):
    if not root: return None
    if key < root.val:
        root.left = bst_delete(root.left, key)
    elif key > root.val:
        root.right = bst_delete(root.right, key)
    else:
        if not root.left:  return root.right
        if not root.right: return root.left
        succ = root.right
        while succ.left: succ = succ.left
        root.val = succ.val
        root.right = bst_delete(root.right, succ.val)
    return root
```

#### Validate

Pass min/max bounds down (or check that an in-order traversal is strictly increasing).

```python
def is_valid_bst(root, lo=float('-inf'), hi=float('inf')):
    if not root: return True
    if not (lo < root.val < hi): return False
    return (is_valid_bst(root.left, lo, root.val) and
            is_valid_bst(root.right, root.val, hi))
```

#### Problems

**To solve:**

- ⬜ [Search in a Binary Search Tree](https://leetcode.com/problems/search-in-a-binary-search-tree/) — find the node with value `val`
- ⬜ [Delete Node in a BST](https://leetcode.com/problems/delete-node-in-a-bst/) — two children: replace with the in-order successor
- ⬜ ⭐ [Validate Binary Search Tree](https://leetcode.com/problems/validate-binary-search-tree/) — pass (low, high) bounds down, or check in-order is increasing
- ⬜ [Kth Smallest Element in a BST](https://leetcode.com/problems/kth-smallest-element-in-a-bst/) — in-order, stop at k

### Advanced Concepts

#### Lowest Common Ancestor (LCA)

**Binary tree (general):** if `p` or `q` is `root`, return `root`; else recurse both sides. If both come back non-null, `root` is the LCA.

```python
def lca(root, p, q):
    if not root or root is p or root is q: return root
    L = lca(root.left, p, q)
    R = lca(root.right, p, q)
    if L and R: return root
    return L or R
```

**BST (faster):** use the ordering — both values smaller → go left; both larger → go right; else `root` is the split point.

```python
def lca_bst(root, p, q):
    while root:
        if p.val < root.val and q.val < root.val:   root = root.left
        elif p.val > root.val and q.val > root.val: root = root.right
        else: return root
```

#### Construct Tree from Traversals

Root = `preorder[0]`. Its index in `inorder` splits the remaining values into the left and right subtrees.

```python
def build(preorder, inorder):
    idx = {v: i for i, v in enumerate(inorder)}
    self_pre = [0]                               # pointer into preorder
    def go(lo, hi):
        if lo > hi: return None
        val = preorder[self_pre[0]]; self_pre[0] += 1
        node = TreeNode(val)
        m = idx[val]
        node.left  = go(lo, m - 1)
        node.right = go(m + 1, hi)
        return node
    return go(0, len(inorder) - 1)
```

#### Serialize / Deserialize

Pre-order with a sentinel (`#`) for null children works for any binary tree.

```python
def serialize(root):
    out = []
    def go(node):
        if not node: out.append('#'); return
        out.append(str(node.val))
        go(node.left); go(node.right)
    go(root)
    return ','.join(out)

def deserialize(s):
    it = iter(s.split(','))
    def go():
        v = next(it)
        if v == '#': return None
        node = TreeNode(int(v))
        node.left  = go()
        node.right = go()
        return node
    return go()
```

#### Tree DP

Each node returns a tuple of "states" to its parent. See [Pattern 9: Tree DP](dp.md#pattern-9-tree-dp) (Tree DP) for the full pattern.

```python
def rob(root):                                   # House Robber III
    def dp(n):
        if not n: return (0, 0)                   # (rob this node, skip it)
        lr, ls = dp(n.left)
        rr, rs = dp(n.right)
        return (n.val + ls + rs, max(lr, ls) + max(rr, rs))
    return max(dp(root))
```

#### Problems

**To solve:**

- ⬜ [Lowest Common Ancestor of a Binary Search Tree](https://leetcode.com/problems/lowest-common-ancestor-of-a-binary-search-tree/) — walk down until p and q split sides
- ⬜ ⭐ [Lowest Common Ancestor of a Binary Tree](https://leetcode.com/problems/lowest-common-ancestor-of-a-binary-tree/) — LCA in a plain binary tree
- ⬜ [Construct Binary Tree from Preorder and Inorder Traversal](https://leetcode.com/problems/construct-binary-tree-from-preorder-and-inorder-traversal/) — preorder[0] is the root; its in-order index splits the sizes
- ⬜ ⭐ [Serialize and Deserialize Binary Tree](https://leetcode.com/problems/serialize-and-deserialize-binary-tree/) — pre-order with `#` for null
- ⬜ ⭐ [Binary Tree Maximum Path Sum](https://leetcode.com/problems/binary-tree-maximum-path-sum/) — return the best one-sided gain; update answer with left + right + val


## Trie

A tree where each node represents a character. Paths from root spell out stored strings. Used for prefix lookup, autocomplete, dictionary, longest common prefix.

### Properties

- Each node has up to `k` children (k = alphabet size, 26 for lowercase).
- A node is marked `end` if some inserted word terminates there.
- Insert / search / delete / prefix-search: `O(L)` where `L` = word length.
- Space: `O(N * L * k)` worst case (N = number of words).

### Node

```python
class TrieNode:
    def __init__(self):
        self.children = {}   # char -> TrieNode
        self.end = False     # True if a word ends here
```

### Trie with CRUD

```python
class Trie:
    def __init__(self):
        self.root = TrieNode()

    # CREATE / UPDATE — insert a word
    def insert(self, word: str) -> None:
        node = self.root
        for ch in word:
            if ch not in node.children:
                node.children[ch] = TrieNode()
            node = node.children[ch]
        node.end = True

    # READ — exact word lookup
    def search(self, word: str) -> bool:
        node = self.root
        for ch in word:
            if ch not in node.children:
                return False
            node = node.children[ch]
        return node.end

    # READ — prefix lookup
    def starts_with(self, prefix: str) -> bool:
        node = self.root
        for ch in prefix:
            if ch not in node.children:
                return False
            node = node.children[ch]
        return True

    # DELETE — remove a word, prune dead branches
    def delete(self, word: str) -> bool:

        def helper(node: TrieNode, word: str, index: int) -> bool:
            if index == len(word):
                if not node.end:
                    return False        # word not present
                node.end = False
                return len(node.children) == 0   # prune if leaf
            ch = word[index]
            child = node.children.get(ch)
            if child is None:
                return False
            should_prune = helper(child, word, index + 1)
            if should_prune:
                del node.children[ch]
                return not node.end and len(node.children) == 0
            return False

        return helper(self.root, word, 0)
```

### Usage

```python
t = Trie()
t.insert("apple")
t.insert("app")

t.search("apple")      # True
t.search("appl")       # False
t.starts_with("appl")  # True

t.delete("apple")
t.search("apple")      # False
t.search("app")        # True   (still present)
```

### Common problems

**To solve:**

- ⬜ ⭐ [Implement Trie (Prefix Tree)](https://leetcode.com/problems/implement-trie-prefix-tree/) — insert / search / startsWith
- ⬜ [Design Add and Search Words Data Structure](https://leetcode.com/problems/design-add-and-search-words-data-structure/) — DFS over all children at a `.`
- ⬜ ⭐ [Word Search II](https://leetcode.com/problems/word-search-ii/) — trie of words + DFS on the board; prune finished branches
- ⬜ [Search Suggestions System](https://leetcode.com/problems/search-suggestions-system/) — sort products; for each typed prefix, binary-search (or walk a trie) and take the next 3 matches


## Heaps

A **heap** is a **complete binary tree** (every level full except possibly the last, which fills left to right) that satisfies the **heap property**:

- **Min-heap:** every parent ≤ its children → smallest element at the root
- **Max-heap:** every parent ≥ its children → largest element at the root

```
      Min-heap                         Max-heap
         5                                30
       /   \                            /    \
      11    12                        15      18
     / \   / \                       / \     / \
    20 25 30 18                     10 12   9   8

   root = minimum                  root = maximum
```

#### Stored as an array, not with pointers

A complete binary tree maps perfectly onto an array — index math replaces child/parent pointers.

```
        5(0)
       /    \                  index:  0   1   2   3   4   5   6
    11(1)   12(2)             value:  [ 5, 11, 12, 20, 25, 30, 18 ]
    /  \    /  \
 20(3) 25(4) 30(5) 18(6)

  left(i)   = 2*i + 1
  right(i)  = 2*i + 2
  parent(i) = (i - 1) // 2
```

#### Why an array (and why heaps over BST for priority queues)

- **Height is `log n`** — it's a complete tree, so operations are `O(log n)`.
- **No pointer memory** — no `left`/`right`/`parent` references to store.
- **Cache friendly** — contiguous array → better locality of reference than a pointer-based BST.
- **Build in `O(n)`** — `heapify` builds a heap in linear time vs `O(n log n)` to build a balanced BST.

That combination (fast build, no pointers, cache locality) is why **priority queues use heaps, not BSTs**.

### Heaps in Python

Python's `heapq` module is a **min-heap** over a plain list.

```python
import heapq

pq = []
heapq.heappush(pq, 5)        # push        O(log n)
heapq.heappush(pq, 1)
heapq.heappush(pq, 3)
pq[0]                        # peek min    O(1)   → 1
heapq.heappop(pq)            # pop min     O(log n) → 1

arr = [5, 1, 4, 2, 30, 25]
heapq.heapify(arr)           # build heap in-place, O(n)
```

**Max-heap:** `heapq` has no max-heap, so **negate the values** (or wrap as `(-key, item)`).

```python
heapq.heappush(pq, -x)       # push
top = -heapq.heappop(pq)     # pop max
```

For reference, in C++ it's the opposite default:

```cpp
priority_queue<int> pq;                                // max-heap
priority_queue<int, vector<int>, greater<int>> pq;     // min-heap
```

### Core operations (implemented from scratch)

Understanding `heapq` means understanding these. All examples are **min-heaps**.

#### Heapify (sift-down) — `O(log n)`

Fix a single violation by pushing the value at `i` down to its correct spot. Assumes the subtrees below `i` are already valid heaps.

```python
def heapify(arr, n, i):                  # min-heapify subtree rooted at i
    smallest = i
    l, r = 2*i + 1, 2*i + 2
    if l < n and arr[l] < arr[smallest]:
        smallest = l
    if r < n and arr[r] < arr[smallest]:
        smallest = r
    if smallest != i:
        arr[i], arr[smallest] = arr[smallest], arr[i]
        heapify(arr, n, smallest)        # recurse into the affected subtree
```

#### Build heap — `O(n)`

Heapify every internal node, starting from the **last non-leaf** (`n//2 - 1`) up to the root. Leaves are already valid heaps, so they're skipped. The work telescopes to `O(n)`, not `O(n log n)`.

```python
def build_heap(arr):
    n = len(arr)
    for i in range(n // 2 - 1, -1, -1):  # last non-leaf → root
        heapify(arr, n, i)
```

#### Insert (sift-up) — `O(log n)`

Append at the end, then bubble up while smaller than the parent.

```python
def push(arr, x):
    arr.append(x)
    i = len(arr) - 1
    while i > 0 and arr[(i - 1) // 2] > arr[i]:
        p = (i - 1) // 2
        arr[p], arr[i] = arr[i], arr[p]
        i = p
```

#### Extract-min — `O(log n)`

Swap root with the last element, pop it off, then sift the new root down.

```python
def pop_min(arr):
    arr[0], arr[-1] = arr[-1], arr[0]
    mn = arr.pop()
    heapify(arr, len(arr), 0)
    return mn
```

#### Delete at index — `O(log n)`

Set the key to `-inf`, sift it up to the root, then extract-min.

```python
def delete(arr, i):
    arr[i] = float('-inf')
    while i > 0 and arr[(i - 1) // 2] > arr[i]:
        p = (i - 1) // 2
        arr[p], arr[i] = arr[i], arr[p]
        i = p
    pop_min(arr)
```

#### Heap sort — `O(n log n)`

Build a **max-heap**, then repeatedly move the root (largest) to the end and shrink the heap. Sorts ascending in place.

```python
def max_heapify(arr, n, i):
    largest = i
    l, r = 2*i + 1, 2*i + 2
    if l < n and arr[l] > arr[largest]: largest = l
    if r < n and arr[r] > arr[largest]: largest = r
    if largest != i:
        arr[i], arr[largest] = arr[largest], arr[i]
        max_heapify(arr, n, largest)

def heap_sort(arr):
    n = len(arr)
    for i in range(n // 2 - 1, -1, -1):  # build max-heap
        max_heapify(arr, n, i)
    for end in range(n - 1, 0, -1):
        arr[0], arr[end] = arr[end], arr[0]   # largest to the back
        max_heapify(arr, end, 0)              # restore on the shrunk heap
```

#### Complexity summary

| Operation      | Time       |
|----------------|------------|
| peek min/max   | `O(1)`     |
| push / insert  | `O(log n)` |
| pop / extract  | `O(log n)` |
| delete         | `O(log n)` |
| build heap     | `O(n)`     |
| heap sort      | `O(n log n)` |

### Pattern 1: Top-K

**When:** "k largest / smallest / most frequent / closest" — anything asking for the top `k` out of `n`.

**Key trick:** to keep the **k largest**, use a **min-heap of size k**. The smallest of your top-k sits at the root; whenever the heap exceeds `k`, pop it. Runs in `O(n log k)` — cheaper than sorting (`O(n log n)`) when `k` is small.

> For the **k smallest**, flip it: use a **max-heap of size k** (negate values).

#### Example: Top K Frequent Elements

Return the `k` most frequent values in `nums`. Three ways, from brute to optimal:

```python
from collections import Counter
import heapq

# 1) Counter.most_common(k) — O(n log k) (uses heapq.nlargest internally)
def topKFrequent(nums, k):
    freq = Counter(nums)
    return [x for x, _ in freq.most_common(k)]

# 2) Max-heap of ALL items, pop k times — O(n + k log n)
def topKFrequent(nums, k):
    freq = Counter(nums)
    heap = [(-cnt, x) for x, cnt in freq.items()]
    heapq.heapify(heap)
    return [heapq.heappop(heap)[1] for _ in range(k)]

# 3) Min-heap of size k — O(n log k)   ← best when k << n
def topKFrequent(nums, k):
    freq = Counter(nums)
    heap = []                              # holds (count, value)
    for x, cnt in freq.items():
        heapq.heappush(heap, (cnt, x))
        if len(heap) > k:                  # drop the least frequent so far
            heapq.heappop(heap)
    return [x for _, x in heap]
```

Approach 3 is the pattern: **push everything, but never let the heap grow past k.** What survives is your answer.

#### Example: Kth largest element

Same idea — a min-heap of size `k`, and the root *is* the k-th largest.

```python
def kth_largest(nums, k):
    heap = nums[:k]
    heapq.heapify(heap)
    for x in nums[k:]:
        if x > heap[0]:
            heapq.heapreplace(heap, x)     # pop + push in one sift
    return heap[0]
```

#### K-way merge (a Top-K variant)

Same machinery when merging `k` sorted streams: seed the heap with the head of each stream, pop the min, push its successor.

```python
def merge_k_lists(lists):
    heap = []
    for i, node in enumerate(lists):
        if node:
            heapq.heappush(heap, (node.val, i, node))   # i breaks val ties
    dummy = tail = ListNode(0)
    while heap:
        val, i, node = heapq.heappop(heap)
        tail.next = node; tail = node
        if node.next:
            heapq.heappush(heap, (node.next.val, i, node.next))
    return dummy.next
```

#### Problems

**Top-K**

##### ✅ ⭐ Top K Frequent Elements

The `k` most frequent values. · [LeetCode](https://leetcode.com/problems/top-k-frequent-elements/)

*Approach 1: size-k min-heap — O(n log k)*

```python
class Solution:
    def topKFrequent(self, nums: List[int], k: int) -> List[int]:
        mp = defaultdict(int)
        for num in nums:
            mp[num] += 1

        heap = []
        for key, val in mp.items():
            if len(heap) == k and heap[0][0] < val:
                heapq.heappop(heap)
            if len(heap) < k:
                heapq.heappush(heap, (val, key))

        return [key for _, key in heap]
```

*Approach 2: bucket sort — O(n)*

```python
class Solution:
    def topKFrequent(self, nums: List[int], k: int) -> List[int]:
        mp = defaultdict(int)
        for num in nums:
            mp[num] += 1

        bucket = [[] for i in range(len(nums)+1)]
        for num, count in mp.items():
            bucket[count].append(num)

        ans = []
        for arr in bucket[::-1]:
            for num in arr:
                ans.append(num)
                if len(ans) == k:
                    return ans
```

**Idea:** A frequency is at most `n`, so bucket values by count and read buckets from the high end.

**Note:** approach 1 is rebuilt from the commented-out heap version in your submission. As written there it pushed even when it hadn't popped, so the heap could grow past `k`; the `len(heap) < k` guard fixes that.

**To solve:**

- ⬜ [Smallest Number in Infinite Set](https://leetcode.com/problems/smallest-number-in-infinite-set/) — counter for the next untouched number + min-heap (with a set to dedupe) of added-back numbers
- ⬜ [Total Cost to Hire K Workers](https://leetcode.com/problems/total-cost-to-hire-k-workers/) — two min-heaps over the first and last `candidates` workers; pop the cheaper head (ties → left), refill from the middle
- ⬜ [Maximum Subsequence Score](https://leetcode.com/problems/maximum-subsequence-score/) — sort pairs by `nums2` descending; size-k min-heap of `nums1` with a running sum; score = sum × current `nums2`

- ↪ **Kth Largest Element in an Array**: see [Quickselect](linear.md#quickselect)
- ✅ **Merge k Sorted Lists**: see [Singly Linked List](#singly-linked-list)
- ✅ **Meeting Rooms II**: see [Pattern 2: Sweep Line Algorithm](dp.md#pattern-2-sweep-line-algorithm)

### Pattern 2: Two Heaps

**When:** you need the **middle** of a stream, or to balance two groups by size/priority. Split the data into a smaller half and a larger half, each in its own heap.

**Setup:** a **max-heap `lo`** for the smaller half + a **min-heap `hi`** for the larger half. The two roots sit right at the boundary — so the median is always one pop away.

```
       hi  (min-heap, larger half)
        │   root = smallest of the big numbers
     median
        │   root = largest of the small numbers
       lo  (max-heap, smaller half)
```

Keep them balanced: `len(lo) == len(hi)` or `len(lo) == len(hi) + 1`.

#### Example: Find Median from a Data Stream

```python
class MedianFinder:
    def __init__(self):
        self.lo = []                       # max-heap (store negatives)
        self.hi = []                       # min-heap

    def addNum(self, x):
        heapq.heappush(self.lo, -x)                        # add to lo
        heapq.heappush(self.hi, -heapq.heappop(self.lo))   # move lo's max to hi
        if len(self.hi) > len(self.lo):                    # rebalance
            heapq.heappush(self.lo, -heapq.heappop(self.hi))

    def findMedian(self):
        if len(self.lo) > len(self.hi):
            return -self.lo[0]                             # odd count
        return (-self.lo[0] + self.hi[0]) / 2              # even count
```

Every `addNum` funnels the value through `lo → hi`, then rebalances so `lo` never falls behind — `O(log n)` per insert, `O(1)` median.

#### Problems

##### ✅ ⭐ Find Median from Data Stream

addNum / findMedian on a stream. · [LeetCode](https://leetcode.com/problems/find-median-from-data-stream/)

*Approach 1: sort on every query — O(n log n) per findMedian*

```python
class MedianFinder:
    def __init__(self):
        self.arr = []

    def addNum(self, num: int) -> None:
        self.arr.append(num)

    def findMedian(self) -> float:
        self.arr.sort()
        l = len(self.arr)
        if l%2 != 0:
            return self.arr[l//2]
        else:
            return (self.arr[l//2] + self.arr[(l-1)//2])/2
```

*Approach 2: two heaps — O(log n) add, O(1) median*

```python
class MedianFinder:
    def __init__(self):
        self.minm = []
        self.maxm = []

    def addNum(self, num: int) -> None:
        if self.minm and num > self.minm[0]:
            heapq.heappush(self.minm, num)
        else:
            heapq.heappush(self.maxm, -num)

        if len(self.minm) > len(self.maxm) + 1:
            val = -1 * heapq.heappop(self.minm)
            heapq.heappush(self.maxm, val)

        if len(self.maxm) > len(self.minm) + 1:
            val = -1 * heapq.heappop(self.maxm)
            heapq.heappush(self.minm, val)

    def findMedian(self) -> float:
        if len(self.minm) == len(self.maxm):
            return (self.minm[0] - 1*self.maxm[0])/2
        elif len(self.minm) > len(self.maxm):
            return self.minm[0]
        else:
            return -self.maxm[0]
```

**Idea:** `maxm` (a max-heap via negation) holds the smaller half and `minm` the larger half. Push to the correct side, then move one element across if the sizes differ by more than 1. The median is a top, or the average of both tops.

### Pitfalls

| Pitfall                                        | Fix                                                   |
|------------------------------------------------|-------------------------------------------------------|
| Max-heap with `heapq`                          | Negate the value, or wrap as `(-key, item)`           |
| `heappush` on a list that isn't heap-ordered   | `heapify(list)` first                                 |
| Comparing un-orderable objects on a tie        | Add an index/counter as a tiebreaker: `(key, i, obj)` |
| Two-heaps drifting out of balance              | Always route through one heap, then rebalance sizes   |
