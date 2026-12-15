import statistics


def window_medians(nums, k):
    if k < 1 or k > len(nums):
        raise ValueError("bad k")
    return [int(statistics.median(nums[i:i + k])) for i in range(len(nums) - k + 1)]
