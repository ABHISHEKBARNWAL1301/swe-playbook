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
            
