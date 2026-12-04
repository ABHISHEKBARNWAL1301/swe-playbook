# Graphs

BFS/DFS, topological sort, union-find, shortest paths, MST and SCC.

## Contents

- [Graphs](#graphs-1)
  - [Representation](#representation)
  - [Traversal](#traversal)
  - [Topological Sorting](#topological-sorting)
  - [Questions](#questions)
  - [Disjoint Set Union (DSU) / Union-Find](#disjoint-set-union-dsu--union-find)
  - [Shortest Path Algorithms](#shortest-path-algorithms)
  - [Cycle Detection](#cycle-detection)
  - [Minimum Spanning Tree (MST)](#minimum-spanning-tree-mst)
  - [Strongly Connected Components](#strongly-connected-components)
  - [Bridges & Articulation Points](#bridges--articulation-points)
  - [Tarjan's Algorithm (SCC via low-link)](#tarjans-algorithm-scc-via-low-link)
  - [Quick reference](#quick-reference)

---

## Graphs

A graph is a nonlinear data structure consisting of nodes and edges. Every algorithm below builds on two primitives — BFS and DFS.

### Representation

```python

from collections import defaultdict, deque
# Unweighted graph
graph = defaultdict(list)
graph['A'].append('B')
graph['A'].append('C')

# Weighted graph
weighted_graph = defaultdict(list)
weighted_graph['A'].append(('B', 2))
weighted_graph['A'].append(('C', 4))
```

The `graph['A'].append('B')` calls above build this — each key maps to a list of its neighbours (an **adjacency list**):

```
Unweighted                 Weighted                 Adjacency list (dict)
                                                     graph = {
      A                        A                       'A': ['B', 'C'],
     / \                      / \                       'B': [],
    B   C                  2 /   \ 4                     'C': [],
                            B     C                    }
   directed A→B, A→C      edge labels = weights
```

To make it **undirected**, add the edge both ways — `graph['B'].append('A')` as well. A fuller example and its picture:

```python
graph = defaultdict(list)
for u, v in [('A','B'), ('A','C'), ('B','D'), ('C','D')]:
    graph[u].append(v)
    graph[v].append(u)          # drop this line for a directed graph
```

```
        A                graph = {
       / \                 'A': ['B', 'C'],
      B   C                'B': ['A', 'D'],
       \ /                 'C': ['A', 'D'],
        D                  'D': ['B', 'C'],
                         }
   undirected: every edge stored on both endpoints
```

### Traversal

#### BFS

```python
def bfs_unweighted(graph, start, visited):
    queue = deque([start])
    visited.add(start)
    
    while queue:
        node = queue.popleft()
        print(node, end=" ")  # Process the node
        
        # Visit all unvisited neighbors
        for neighbor in graph[node]:
            if neighbor not in visited:
                queue.append(neighbor)
                visited.add(neighbor)

def bfs(graph):
    visited = set()
    for i in graph:
        if i not in visited:
            bfs_unweighted(graph, i, visited)
```    
#### Problems

##### ✅ ⭐ Rotting Oranges

Minutes until every orange is rotten, or -1. · [LeetCode](https://leetcode.com/problems/rotting-oranges/)

```python
class Solution:
    def orangesRotting(self, grid: List[List[int]]) -> int:
        ROWS, COLS = len(grid), len(grid[0])
        queue = deque()
        numFresh, timer = 0, 0

        for r in range(ROWS):
            for c in range(COLS):
                if grid[r][c] == 2:
                    queue.append((r,c))
                elif grid[r][c] == 1:
                    numFresh += 1

        while queue:
            size = len(queue)
            for _ in range(size):
                r, c = queue.popleft()
                for dr, dc in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                    R = r + dr
                    C = c + dc
                    if  0 <= R < ROWS and 0 <= C < COLS and grid[R][C] == 1:
                        grid[R][C] = 2
                        numFresh -= 1
                        queue.append((R, C))
            if queue:
                timer += 1

        return timer if numFresh == 0 else -1
```

**Idea:** Multi-source BFS: start with every rotten orange in the queue, one BFS level per minute, count down the fresh oranges. Marking a cell `2` when it's queued doubles as the visited set. O(m·n).

**To solve:**

- ⬜ [Nearest Exit from Entrance in Maze](https://leetcode.com/problems/nearest-exit-from-entrance-in-maze/) — BFS from the entrance; first border cell (not the entrance) popped is the answer

#### DFS

```python
def helper(u, graph, visited):
    visited.add(u)
    print(u)
    for v in graph[u]:
        if v not in visited:
          helper(v,graph, visited)

def dfs(graph):
    visited = set()
    for u in graph:
        if u not in visited:
            helper(u, graph, visited)
```

#### Problems

**Grids (flood fill)**

##### ✅ ⭐ Number of Islands

Count groups of connected `1`s. · [LeetCode](https://leetcode.com/problems/number-of-islands/)

```python
class Solution:
    def numIslands(self, grid: List[List[str]]) -> int:
        ROWS, COLS, num_island = len(grid), len(grid[0]), 0

        def dfs(r, c):
            grid[r][c] = "0"
            for dr, dc in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                R = r + dr
                C = c + dc
                if  0 <= R < ROWS and 0 <= C < COLS and grid[R][C] == "1":
                    dfs(R, C)

        for r in range(ROWS):
            for c in range(COLS):
                if grid[r][c] == "1":
                    num_island += 1
                    dfs(r, c)

        return num_island
```

**Idea:** Each time you hit an unvisited `1`, that's a new island: flood-fill it to `0` so it's never counted again. O(m·n).

##### ✅ Pacific Atlantic Water Flow

Cells whose water can reach both oceans. · [LeetCode](https://leetcode.com/problems/pacific-atlantic-water-flow/)

```python
class Solution:
    def pacificAtlantic(self, heights: List[List[int]]) -> List[List[int]]:
        ROWS, COLS = len(heights), len(heights[0])
        ans = []
        pacific, atlantic = set(), set()

        def dfs(r, c, visited):
            for dr, dc in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                R = r + dr
                C = c + dc
                if  0 <= R < ROWS and 0 <= C < COLS and heights[R][C] >= heights[r][c] and (R,C) not in visited:
                    visited.add((R, C))
                    dfs(R, C, visited)

        for r in range(ROWS):
            for c in range(COLS):
                if r == 0 or c == 0:
                    pacific.add((r, c))
                    dfs(r, c, pacific)
                if r == ROWS - 1 or c == COLS - 1:
                    atlantic.add((r, c))
                    dfs(r, c, atlantic)

        for visit in pacific:
            if visit in atlantic:
                ans.append(visit)

        return ans
```

**Idea:** Flow backwards: DFS uphill from each ocean's border cells. The answer is the cells both searches reach. O(m·n). `pacific & atlantic` on the two sets gives the same result.

**Adjacency lists**

##### ✅ ⭐ Clone Graph

Deep-copy a connected undirected graph. · [LeetCode](https://leetcode.com/problems/clone-graph/)

```python
class Solution:
    def cloneGraph(self, node: Optional['Node']) -> Optional['Node']:
        clone = {}

        def dfs(node):
            if node in clone:
                return clone[node]

            copy = Node(node.val)
            clone[node] = copy
            for ng in node.neighbors:
                copy.neighbors.append(dfs(ng))

            return copy

        return dfs(node) if node else None
```

**Idea:** The `old → copy` map doubles as the visited set, so cycles stop at nodes already cloned. O(V + E).

##### ✅ Number of Connected Components in an Undirected Graph

Count components of an `n`-node graph. · [LeetCode](https://leetcode.com/problems/number-of-connected-components-in-an-undirected-graph/)

```python
class Solution:
    def countComponents(self, n: int, edges: List[List[int]]) -> int:
        def dfs(src):
            visited.add(src)
            for v in graph[src]:
                if v not in visited:
                    dfs(v)

        graph = defaultdict(list)
        for u, v in edges:
            graph[u].append(v)
            graph[v].append(u)

        visited = set()
        res = 0
        for i in range(n):
            if i not in visited:
                res += 1
                dfs(i)

        return res
```

**Idea:** Build the adjacency list, start a DFS from every unvisited node, count the starts. O(V + E). Union-Find ([DSU](#disjoint-set-union-dsu--union-find)) works too: `n` minus the number of successful unions.

**To solve:**

- ⬜ [Number of Provinces](https://leetcode.com/problems/number-of-provinces/) — count components from an adjacency matrix
- ⬜ [Keys and Rooms](https://leetcode.com/problems/keys-and-rooms/) — DFS from room 0 using keys as edges; check every room got visited
- ⬜ [Reorder Routes to Make All Paths Lead to the City Zero](https://leetcode.com/problems/reorder-routes-to-make-all-paths-lead-to-the-city-zero/) — treat roads as undirected, DFS from 0, count edges that point away from 0

#### Bipartite Check (BFS/DFS 2-coloring)

Just a traversal that colors each node the opposite of its parent. A graph is bipartite iff it's 2-colorable iff it has no odd cycles — if you ever reach a neighbor already colored the same as the current node, it isn't bipartite.

```python
def is_bipartite(graph, n):
    color = [-1] * n
    for s in range(n):
        if color[s] != -1: continue
        color[s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            for v in graph[u]:
                if color[v] == -1:
                    color[v] = 1 - color[u]     # opposite color
                    q.append(v)
                elif color[v] == color[u]:      # same color = odd cycle
                    return False
    return True
```

### Topological Sorting

Topological sorting for Directed Acyclic Graph (DAG) is a linear ordering of vertices such that for every directed edge (u, v), vertex u comes before v in the ordering.

Topological sorting can be performed using both:
 - Kahn's Algorithm (BFS + in-degree) — the approach used in your findOrder solution.
 - Depth-First Search (DFS) — a very elegant and widely used approach.

Both produce a valid topological order for a Directed Acyclic Graph (DAG).

#### Kahn's Algorithm (BFS + in-degree)

```python
# Kahn's BFS

from collections import defaultdict, deque

def topological_sort(n, edges):
    """
    n: number of nodes (0 to n-1)
    edges: list of directed edges [u, v] meaning u -> v

    Returns:
        A topological ordering if the graph is a DAG,
        otherwise returns [] if a cycle exists.
    """

    # Step 1: Build graph and compute in-degree
    graph = defaultdict(list)
    in_degree = [0] * n

    for u, v in edges:
        graph[u].append(v)
        in_degree[v] += 1

    # Step 2: Initialize queue with all nodes having in-degree 0
    queue = deque()
    for node in range(n):
        if in_degree[node] == 0:
            queue.append(node)

    # Step 3: Process nodes in BFS order
    topo_order = []

    while queue:
        u = queue.popleft()
        topo_order.append(u)

        for v in graph[u]:
            in_degree[v] -= 1
            if in_degree[v] == 0:
                queue.append(v)

    # Step 4: Check for cycle
    if len(topo_order) == n:
        return topo_order

    # Cycle detected
    return []
```

#### DFS-based Topological Sort

```python

# DFS-Based Topological Sort

def topo_sort_dfs(n, edges):
    graph = [[] for _ in range(n)]
    for u, v in edges:
        graph[u].append(v)

    state = [0] * n   # 0=unvisited, 1=visiting, 2=visited
    result = []

    def dfs(u):
        if state[u] == 1:
            return False      # cycle found
        if state[u] == 2:
            return True       # already processed

        state[u] = 1          # visiting

        for v in graph[u]:
            if not dfs(v):
                return False

        state[u] = 2          # fully processed
        result.append(u)
        return True

    for i in range(n):
        if state[i] == 0:
            if not dfs(i):
                return []     # cycle exists

    return result[::-1]
```

### Questions

##### ✅ Course Schedule II

Return any order to take all courses, or `[]`. · [LeetCode](https://leetcode.com/problems/course-schedule-ii/)

```python
class Solution:
    def findOrder(self, numCourses: int, prerequisites: List[List[int]]) -> List[int]:
        graph  = defaultdict(list)
        indegree = [0]*numCourses

        for edges in prerequisites:
            graph[edges[1]].append(edges[0])
            indegree[edges[0]] += 1

        queue = deque()
        for node in range(numCourses):
            if indegree[node] == 0:
                queue.append(node)

        courses = []
        while queue:
            u = queue.popleft()
            courses.append(u)

            for v in graph[u]:
                indegree[v] -= 1
                if indegree[v] == 0:
                    queue.append(v)

        return courses if len(courses) == numCourses else []
```

**Idea:** Kahn's algorithm: start from courses with in-degree 0, removing one lowers its dependents' in-degree. If fewer than `numCourses` come out, there's a cycle. O(V + E).

**To solve:**

- ⬜ [Alien Dictionary](https://leetcode.com/problems/alien-dictionary/) — first differing letter of adjacent words gives an edge; watch for a prefix coming after its extension

### Disjoint Set Union (DSU) / Union-Find

Disjoint Set Union (DSU), also known as Union-Find, is a data structure used to efficiently maintain a collection of disjoint (non-overlapping) sets.

It supports two fundamental operations:
- Find(x) → Returns the representative (root) of the set containing x.
- Union(x, y) → Merges the sets containing x and y.

**Time complexity:** with both optimizations (**path compression** + **union by rank/size**), each `Find` and `Union` runs in **O(α(n))** amortized — where α is the inverse Ackermann function, effectively constant (α(n) ≤ 4 for any practical n). Without the optimizations it degrades to **O(n)** per operation in the worst case (a chain-like tree). Space is **O(n)**.

| Optimization | Find / Union |
|---|---|
| Naive (no optimization) | O(n) |
| Union by rank/size only | O(log n) |
| Path compression only | O(log n) amortized |
| Both (standard DSU) | O(α(n)) ≈ O(1) |

#### Intuition
Suppose we have the elements:

``` 
{0}, {1}, {2}, {3}, {4}
```

Initially, every element is in its own set.

After performing:
```
union(0, 1)
union(3, 4)
union(1, 4)
```
The sets become:

``` 
{0, 1, 3, 4}, {2}
``` 
Each set is represented by a single root node.

```python
class DSU:
    def __init__(self, n):
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x):
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])  # Path compression
        return self.parent[x]

    def union(self, x, y):
        root_x = self.find(x)
        root_y = self.find(y)

        if root_x == root_y:
            return False   # Already connected

        if self.rank[root_x] < self.rank[root_y]:
            self.parent[root_x] = root_y
        elif self.rank[root_x] > self.rank[root_y]:
            self.parent[root_y] = root_x
        else:
            self.parent[root_y] = root_x
            self.rank[root_x] += 1

        return True
```

#### Problems

##### ✅ Graph Valid Tree

Do `n` nodes and these edges form a tree? · [LeetCode](https://leetcode.com/problems/graph-valid-tree/)

```python
class Solution:
    def validTree(self, n: int, edges: List[List[int]]) -> bool:
        if len(edges) != n - 1:
            return False
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]   # path compression
                x = parent[x]
            return x

        for u, v in edges:
            ru, rv = find(u), find(v)
            if ru == rv:                        # already connected → cycle
                return False
            parent[ru] = rv
        return True
```

**Idea:** A tree has exactly `n - 1` edges and no cycle; with `n - 1` edges, "no cycle" also means connected. A failed union means a cycle. O(E · log n) amortized as written (path compression only); add union by rank/size for O(E · α(n)).

**To solve:**

- ⬜ [Evaluate Division](https://leetcode.com/problems/evaluate-division/) — weighted DSU or DFS

### Shortest Path Algorithms

Find the minimum-cost path from a source to one/all other vertices. Every algorithm here is built on **edge relaxation** — "if going through `u` reaches `v` cheaper than the best known, update `v`." They differ only in the **order** they relax edges, and that order is dictated by the graph's shape (weights, signs, DAG or not).

| Algorithm | Handles | Source→ | Negative edges | Negative cycle | Time |
|---|---|---|---|---|---|
| BFS | unweighted | single | — | — | O(V + E) |
| Dijkstra | non-negative weights | single | ✗ | ✗ | O((V + E) log V) |
| Bellman-Ford | any weights | single | ✓ | detects | O(V · E) |
| Floyd-Warshall | any weights | all pairs | ✓ | detects (diagonal < 0) | O(V³) |
| DAG relax | any weights, DAG only | single | ✓ | impossible (acyclic) | O(V + E) |

#### BFS (unweighted shortest path)

**Use when** every edge has the same cost (grids, "minimum number of steps/moves"). The first time BFS reaches a node, it's via a shortest path, because BFS explores in order of distance.

```python
def bfs_dist(graph, src):
    dist = {src: 0}
    q = deque([src])
    while q:
        u = q.popleft()
        for v in graph[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist
```

#### Dijkstra (non-negative weights)

**Use when** edges have varying **non-negative** weights and you want the single-source shortest paths. A min-heap of `(dist, node)` always pops the closest unprocessed node; once popped it's settled (final). This greedy step is exactly why negative edges break it — a later cheaper detour can't be reconsidered.

```python
import heapq

def dijkstra(graph, src):                       # graph: {u: [(v, w), ...]}
    dist = {src: 0}
    h = [(0, src)]
    while h:
        d, u = heapq.heappop(h)
        if d > dist[u]: continue                 # stale entry
        for v, w in graph[u]:
            nd = d + w
            if nd < dist.get(v, float('inf')):
                dist[v] = nd
                heapq.heappush(h, (nd, v))
    return dist
```

#### Bellman-Ford (handles negative edges, detects negative cycles)

**Use when** the graph has **negative-weight edges**, or you need to detect a negative cycle. Relax every edge `V - 1` times (any shortest path has at most `V - 1` edges). If a relaxation still succeeds on the V-th pass → a negative cycle exists.

```python
def bellman_ford(n, edges, src):                 # edges: [(u, v, w), ...]
    dist = [float('inf')] * n
    dist[src] = 0
    for _ in range(n - 1):
        for u, v, w in edges:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
    for u, v, w in edges:                        # negative cycle check
        if dist[u] + w < dist[v]:
            return None
    return dist
```

#### Floyd-Warshall (all-pairs)

**Use when** you need shortest paths between **every pair** of vertices, and the graph is small (`V ≤ ~400`, since it's `O(V³)`). `dist[i][j]` is improved by trying each vertex `k` as an intermediate. A negative value on the diagonal afterward means a negative cycle.

```python
def floyd_warshall(n, edges):
    dist = [[float('inf')] * n for _ in range(n)]
    for i in range(n): dist[i][i] = 0
    for u, v, w in edges: dist[u][v] = w
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if dist[i][k] + dist[k][j] < dist[i][j]:
                    dist[i][j] = dist[i][k] + dist[k][j]
    return dist
```

#### DAG (topological order + relax)

On a DAG there are no cycles, so process vertices in **topological order** and relax each one's outgoing edges. Every node is finalized before its successors are touched — one linear pass, and it handles **negative weights** too (no cycles to break the assumption).

```python
def dag_shortest_path(n, edges, src):            # edges: [(u, v, w), ...]
    graph = [[] for _ in range(n)]
    indeg = [0] * n
    for u, v, w in edges:
        graph[u].append((v, w))
        indeg[v] += 1

    q = deque(u for u in range(n) if indeg[u] == 0)
    topo = []
    while q:                                     # Kahn's topological sort
        u = q.popleft()
        topo.append(u)
        for v, w in graph[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)

    dist = [float('inf')] * n
    dist[src] = 0
    for u in topo:                               # relax in topological order
        if dist[u] == float('inf'): continue
        for v, w in graph[u]:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
    return dist
```

#### Problems

##### ✅ Network Delay Time

Time for a signal from `k` to reach every node, or -1. · [LeetCode](https://leetcode.com/problems/network-delay-time/)

*Approach 1: Dijkstra — O(E log V)*

```python
class Solution:
    def networkDelayTime(self, times: List[List[int]], n: int, k: int) -> int:
        graph = defaultdict(list)
        for (u, v, w) in times:
            graph[u].append((v, w))

        dist = {k: 0}
        h = [(0, k)]

        while h:
            d, u = heapq.heappop(h)

            for v, w in graph[u]:
                nd = d + w
                if dist.get(v, float('inf')) > nd:
                    dist[v] = nd
                    heapq.heappush(h, (nd, v))

        if len(dist) != n:
            return -1

        return max(dist.values())
```

*Approach 2: Floyd–Warshall — O(V³)*

```python
class Solution:
    def networkDelayTime(self, times: List[List[int]], n: int, k: int) -> int:
        dist = [[float('inf')] * n for _ in range(n)]
        for u, v, w in times: dist[u-1][v-1] = w
        for i in range(n): dist[i][i] = 0

        for mid in range(n):
            for i in range(n):
                for j in range(n):
                    if dist[i][mid] + dist[mid][j] < dist[i][j]:
                        dist[i][j] = dist[i][mid]+ dist[mid][j]

        ans = max(dist[k - 1])

        if ans == float('inf'):
            return -1

        return ans
```

*Approach 3: Bellman–Ford — O(V·E)*

```python
class Solution:
    def networkDelayTime(self, times: List[List[int]], n: int, k: int) -> int:
        graph = defaultdict(list)
        for u, v, w in times:
            graph[u].append((v, w))

        dist = [float('inf')] * n
        dist[k-1] = 0

        for _ in range(n - 1):
            for u, v, w in times:
                if dist[v-1] > dist[u-1] + w:
                    dist[v-1] = dist[u-1] + w

        ans = max(dist)
        if ans == float("inf"):
            return -1

        return ans
```

**Idea:** The answer is the largest shortest-path distance from `k`. Dijkstra is the right tool (non-negative weights); Floyd–Warshall computes all pairs and reads row `k`; Bellman–Ford relaxes every edge `n - 1` times.

**Note:** in the Dijkstra version a popped entry can be stale; adding `if d > dist[u]: continue` after the pop skips it. The Bellman–Ford version builds `graph` but never uses it, so those lines can go.

### Cycle Detection

The method depends on whether the graph is **undirected** or **directed** — the two need different rules.

| Graph | Techniques |
|---|---|
| Undirected | DFS/BFS with a **parent** check, or **DSU** (cycle if an edge's endpoints are already connected) |
| Directed | DFS with a **recursion-stack** check (back edge = cycle), or **Kahn's** (leftover nodes = cycle) |

---

#### Undirected — DFS / BFS (parent check)

Traverse the graph. If you reach an already-visited neighbor that **isn't the node you came from** (the parent), it's reachable by a second route → a cycle. The parent check is essential: without it the edge `u–v` looks like a cycle the instant you see `u` again from `v`.

```python
def has_cycle(graph):                     # DFS version
    visited = set()
    for node in graph:
        if node not in visited:
            if dfs_cycle(graph, node, visited, parent=-1):
                return True
    return False

def dfs_cycle(graph, u, visited, parent):
    visited.add(u)
    for v in graph[u]:
        if v not in visited:
            if dfs_cycle(graph, v, visited, u):   # u becomes the parent
                return True
        elif v != parent:                          # visited & not parent → cycle
            return True
    return False
```

```python
def bfs_cycle(graph, start, visited):     # BFS version
    queue = deque([(start, -1)])          # (node, parent)
    visited.add(start)
    while queue:
        u, parent = queue.popleft()
        for v in graph[u]:
            if v not in visited:
                visited.add(v)
                queue.append((v, u))
            elif v != parent:             # visited & not parent → cycle
                return True
    return False
```

#### Undirected — DSU (Union-Find)

For each edge `(u, v)`: if `u` and `v` are **already in the same set**, this edge closes a cycle. Otherwise union them. `O(α(n))` per edge.

```python
def has_cycle_dsu(n, edges):
    dsu = DSU(n)
    for u, v in edges:
        if dsu.find(u) == dsu.find(v):    # already connected → cycle
            return True
        dsu.union(u, v)
    return False
```

---

#### Directed graphs → it's just topological sort

Directed cycle detection is the **same algorithm** as [Topological Sorting](#topological-sorting) — no new code needed:

- **DFS-based** — the 3-state (unvisited / on-stack / done) DFS already returns a cycle flag when it revisits an on-stack node (a back edge). See [DFS-based Topological Sort](#dfs-based-topological-sort).
- **Kahn's BFS** — if the topo order can't place every node (`len(topo_order) != n`), the leftover nodes form a cycle. See [Kahn's Algorithm](#kahns-algorithm-bfs--in-degree).

---

#### Problems

##### ✅ ⭐ Course Schedule

Can you finish every course? (Is the prerequisite graph acyclic?) · [LeetCode](https://leetcode.com/problems/course-schedule/)

```python
class Solution:
    def canFinish(self, numCourses: int, prerequisites: List[List[int]]) -> bool:
        graph  = defaultdict(list)
        indegree = [0]*numCourses

        for edges in prerequisites:
            graph[edges[1]].append(edges[0])
            indegree[edges[0]] += 1

        queue = deque()
        for node in range(numCourses):
            if indegree[node] == 0:
                queue.append(node)

        courses = []
        while queue:
            u = queue.popleft()
            courses.append(u)

            for v in graph[u]:
                indegree[v] -= 1
                if indegree[v] == 0:
                    queue.append(v)

        return len(courses) == numCourses
```

**Idea:** Same Kahn's algorithm as Course Schedule II: possible exactly when every course gets dequeued. A counter is enough instead of the `courses` list. O(V + E).

### Minimum Spanning Tree (MST)

Connect all `V` nodes with `V - 1` edges, minimizing total weight. Undirected, weighted, connected graph.

#### Kruskal (sort edges + Union-Find)

```python
def kruskal(n, edges):                           # edges: [(w, u, v), ...]
    edges.sort()
    parent = list(range(n))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    total, used = 0, 0
    for w, u, v in edges:
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            total += w; used += 1
            if used == n - 1: break
    return total
```

#### Prim (heap-based)

Like Dijkstra but tracks edge weights, not path sums.

```python
def prim(graph, n):                              # graph: {u: [(v, w), ...]}
    visited = {0}
    h = [(w, v) for v, w in graph[0]]
    heapq.heapify(h)
    total = 0
    while h and len(visited) < n:
        w, u = heapq.heappop(h)
        if u in visited: continue
        visited.add(u); total += w
        for v, w2 in graph[u]:
            if v not in visited:
                heapq.heappush(h, (w2, v))
    return total
```

### Strongly Connected Components

A **strongly connected component (SCC)** is a maximal set of vertices in a **directed** graph where every vertex is reachable from every other vertex in the set. (Undirected graphs just have "connected components" — reachability is automatically mutual there.)

```
   1 ──▶ 0 ───▶ 3        SCCs: {0, 1, 2}  (0→2→1→0 cycle)
   ▲     │      │              {3}
   │     ▼      ▼              {4}
   2 ◀───┘      4        collapse each SCC to a node ⇒ a DAG (the "condensation")
```

#### Kosaraju's Algorithm

Two DFS passes, `O(V + E)`:

1. DFS the original graph, pushing each vertex onto a stack **when it finishes** (post-order).
2. **Reverse** every edge (transpose the graph).
3. Pop vertices off the stack; each DFS on the reversed graph collects exactly one SCC.

Why it works: the stack orders vertices by finish time, so the vertex on top belongs to a "source" SCC of the condensation. Reversing the edges makes that source a sink — so a DFS from it can't escape its own SCC, cleanly carving out one component at a time.

```python
def kosaraju(n, adj):                     # adj: adjacency list over 0..n-1
    visited = [False] * n
    order = []

    # Pass 1: record vertices by finish time
    def dfs1(u):
        visited[u] = True
        for v in adj[u]:
            if not visited[v]:
                dfs1(v)
        order.append(u)                   # pushed once fully explored

    for i in range(n):
        if not visited[i]:
            dfs1(i)

    # Pass 2: transpose the graph
    radj = [[] for _ in range(n)]
    for u in range(n):
        for v in adj[u]:
            radj[v].append(u)

    # Pass 3: DFS on the transpose in reverse finish order
    visited = [False] * n
    sccs = []

    def dfs2(u, comp):
        visited[u] = True
        comp.append(u)
        for v in radj[u]:
            if not visited[v]:
                dfs2(v, comp)

    for u in reversed(order):
        if not visited[u]:
            comp = []
            dfs2(u, comp)
            sccs.append(comp)

    return sccs                           # len(sccs) = number of SCCs
```

Pure SCC problems are uncommon on LeetCode; the low-link idea usually shows up as bridges ([Bridges & Articulation Points](#bridges--articulation-points)) or as reachability.

### Bridges & Articulation Points

Both are found by a single DFS that tracks two timestamps per vertex — this is the **low-link** idea that Tarjan's SCC (next) reuses.

- `disc[u]` — **discovery time**: the order in which DFS first reaches `u`.
- `low[u]`  — the **lowest `disc`** reachable from `u`'s subtree using tree edges plus **at most one back edge**.

A **bridge** is an edge whose removal disconnects the graph. An **articulation point** is a vertex whose removal disconnects it. Both come out of comparing a child's `low` against the parent's `disc`, in `O(V + E)`.

**Bridge:** the tree edge `u → v` is a bridge when `low[v] > disc[u]` — nothing in `v`'s subtree can reach `u` or anything above it except through this edge.

```python
def find_bridges(n, adj):
    disc = [-1] * n
    low  = [0] * n
    timer = [0]
    bridges = []

    def dfs(u, parent):
        disc[u] = low[u] = timer[0]; timer[0] += 1
        for v in adj[u]:
            if v == parent:
                continue
            if disc[v] == -1:                 # tree edge
                dfs(v, u)
                low[u] = min(low[u], low[v])
                if low[v] > disc[u]:          # v can't reach u or above
                    bridges.append((u, v))
            else:                             # back edge
                low[u] = min(low[u], disc[v])

    for i in range(n):
        if disc[i] == -1:
            dfs(i, -1)
    return bridges
```

**Articulation point:** a non-root `u` is an AP if some child `v` has `low[v] >= disc[u]` (that subtree has no back edge climbing above `u`). The **root** is an AP only if it has **more than one** DFS child.

```python
def articulation_points(n, adj):
    disc = [-1] * n
    low  = [0] * n
    timer = [0]
    ap = set()

    def dfs(u, parent):
        disc[u] = low[u] = timer[0]; timer[0] += 1
        child = 0
        for v in adj[u]:
            if v == parent:
                continue
            if disc[v] == -1:
                child += 1
                dfs(v, u)
                low[u] = min(low[u], low[v])
                if parent != -1 and low[v] >= disc[u]:
                    ap.add(u)
            else:
                low[u] = min(low[u], disc[v])
        if parent == -1 and child > 1:        # root with 2+ subtrees
            ap.add(u)

    for i in range(n):
        if disc[i] == -1:
            dfs(i, -1)
    return ap
```

### Tarjan's Algorithm (SCC via low-link)

Tarjan finds SCCs in a **single DFS** using the same `disc` / `low` timestamps, plus a **stack of the current path** and an `on_stack` flag. Only edges to vertices *still on the stack* update `low` (they're part of the current, unfinished SCC). When a vertex satisfies `low[u] == disc[u]`, it's the **root** of an SCC — pop the stack down to it to emit that component.

```python
def tarjan_scc(n, adj):
    disc = [-1] * n
    low  = [0] * n
    on_stack = [False] * n
    timer = [0]
    stack = []
    sccs = []

    def dfs(u):
        disc[u] = low[u] = timer[0]; timer[0] += 1
        stack.append(u); on_stack[u] = True
        for v in adj[u]:
            if disc[v] == -1:                 # tree edge
                dfs(v)
                low[u] = min(low[u], low[v])
            elif on_stack[v]:                 # edge into the current SCC
                low[u] = min(low[u], disc[v])
        if low[u] == disc[u]:                 # u is an SCC root
            comp = []
            while True:
                w = stack.pop(); on_stack[w] = False
                comp.append(w)
                if w == u:
                    break
            sccs.append(comp)

    for i in range(n):
        if disc[i] == -1:
            dfs(i)
    return sccs
```

> Tarjan vs Kosaraju: same `O(V + E)`, but Tarjan does it in **one** DFS (no transpose) at the cost of the extra stack bookkeeping.

### Quick reference

| Need                                | Algorithm                    |
|-------------------------------------|------------------------------|
| Connected components                | DFS / BFS / DSU              |
| Shortest path, unweighted           | BFS                          |
| Shortest path, non-neg weights      | Dijkstra                     |
| Shortest path, neg weights          | Bellman-Ford                 |
| Shortest path, all pairs            | Floyd-Warshall               |
| Topological order                   | Kahn's BFS or DFS post-order |
| Cycle in undirected                 | DFS with parent, or DSU      |
| Cycle in directed                   | DFS rec-stack, or Kahn's     |
| MST                                 | Kruskal or Prim              |
| Bipartite check                     | 2-coloring via BFS/DFS       |
| Strongly connected components (dir) | Kosaraju (2 DFS) or Tarjan    |
| Bridges / articulation              | Tarjan (DFS low-link)        |
