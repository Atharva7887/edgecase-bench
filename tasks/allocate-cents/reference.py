def allocate(total, weights):
    if not weights:
        raise ValueError("weights must not be empty")
    if any(w < 0 for w in weights):
        raise ValueError("weights must be non-negative")
    w_sum = sum(weights)
    if w_sum == 0:
        raise ValueError("weights must not all be zero")
    if total < 0:
        return [-x for x in allocate(-total, weights)]
    shares = [total * w // w_sum for w in weights]
    remainders = [total * w % w_sum for w in weights]
    leftover = total - sum(shares)
    order = sorted(range(len(weights)), key=lambda i: (-remainders[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return shares
