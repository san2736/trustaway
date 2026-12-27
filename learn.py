"""How the network learns who to hire: a multi-armed bandit (UCB), the simplest kind of reinforcement learning.

Each agent is one "arm". Hiring it is a "pull". How well the job went is the "reward", from 0 to 1.
"""
from math import log, sqrt

CURIOSITY = 0.15    # a bigger number gives less-tested agents more chances


class Learner:
    def __init__(self):
        self.rewards = {}       # agent id -> list of rewards
        self.caught = set()     # proven cheats get no curiosity bonus

    def add(self, id, reward):
        self.rewards.setdefault(id, []).append(reward)

    def score(self, id, rivals):
        """Average reward so far, plus a bonus that shrinks as we learn more about this agent. From 0 to 1."""
        mine = self.rewards.get(id, [])
        if id in self.caught:
            return sum(mine) / len(mine) if mine else 0.0
        if not mine:
            return 1.0          # never tried, so give it a chance
        everyone = sum(len(self.rewards.get(r, [])) for r in rivals)
        average = sum(mine) / len(mine)
        bonus = CURIOSITY * sqrt(log(everyone) / len(mine))
        return min(1.0, average + bonus)
