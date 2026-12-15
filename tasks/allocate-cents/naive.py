def allocate(total, weights):
    if not weights or any(w < 0 for w in weights) or sum(weights) == 0:
        raise ValueError("bad weights")
    w_sum = sum(weights)
    shares = [int(total * w / w_sum) for w in weights]
    # hand the rounding difference to the biggest weight
    diff = total - sum(shares)
    biggest = max(range(len(weights)), key=lambda i: weights[i])
    shares[biggest] += diff
    return shares
