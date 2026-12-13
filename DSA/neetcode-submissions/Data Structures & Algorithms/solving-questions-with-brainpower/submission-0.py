class Solution:
    def mostPoints(self, questions: list[list[int]]) -> int:
        
        # def helper(i):
        #     if i >= n:
        #         return 0
            
        #     if i in memo:
        #         return memo[i]

        #     skip = helper(i+1)
        #     take = questions[i][0] + helper(i + questions[i][1] + 1)
   
        #     memo[i] =  max(skip, take)
        #     return memo[i]

        # memo = {}
        # n = len(questions)
        # return helper(0)


        n = len(questions)
        dp = [0]*(n+1)

        for i in range(n-1, -1, -1):
            skip = dp[i+1]
            nextq = i + questions[i][1] + 1
            take = questions[i][0] + (dp[nextq] if nextq < n else 0)

            dp[i] =  max(skip, take)

        return dp[0]





