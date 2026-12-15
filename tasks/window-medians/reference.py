import heapq
from collections import defaultdict


class _DualHeap:
    """low: max-heap (negated) holding the smaller half; high: min-heap holding the larger half.

    Deleted values are removed lazily: `pending[x]` counts copies of x scheduled for deletion.
    `low_size`/`high_size` count live elements only. Invariant: low_size == high_size or
    low_size == high_size + 1, and every live value in low <= every live value in high.
    """

    def __init__(self):
        self.low, self.high = [], []
        self.pending = defaultdict(int)
        self.low_size = self.high_size = 0

    def _prune(self, heap, sign):
        while heap:
            x = sign * heap[0]
            if self.pending[x]:
                self.pending[x] -= 1
                heapq.heappop(heap)
            else:
                break

    def _balance(self):
        if self.low_size > self.high_size + 1:
            heapq.heappush(self.high, -heapq.heappop(self.low))
            self.low_size -= 1
            self.high_size += 1
            self._prune(self.low, -1)
        elif self.low_size < self.high_size:
            heapq.heappush(self.low, -heapq.heappop(self.high))
            self.high_size -= 1
            self.low_size += 1
            self._prune(self.high, 1)

    def add(self, x):
        if not self.low or x <= -self.low[0]:
            heapq.heappush(self.low, -x)
            self.low_size += 1
        else:
            heapq.heappush(self.high, x)
            self.high_size += 1
        self._balance()

    def remove(self, x):
        self.pending[x] += 1
        if x <= -self.low[0]:
            self.low_size -= 1
            if x == -self.low[0]:
                self._prune(self.low, -1)
        else:
            self.high_size -= 1
            if self.high and x == self.high[0]:
                self._prune(self.high, 1)
        self._balance()

    def median(self, k):
        if k % 2:
            return -self.low[0]
        return (-self.low[0] + self.high[0]) // 2


def window_medians(nums, k):
    if k < 1 or k > len(nums):
        raise ValueError("k must be between 1 and len(nums)")
    dh = _DualHeap()
    for x in nums[:k]:
        dh.add(x)
    out = [dh.median(k)]
    for i in range(k, len(nums)):
        dh.add(nums[i])
        dh.remove(nums[i - k])
        out.append(dh.median(k))
    return out
