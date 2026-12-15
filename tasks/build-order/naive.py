import heapq


class CycleError(ValueError):
    def __init__(self, nodes):
        super().__init__(str(nodes))
        self.nodes = nodes


def build_order(deps):
    nodes = set(deps)
    for pre in deps.values():
        nodes.update(pre)
    succ = {v: [] for v in nodes}
    indeg = dict.fromkeys(nodes, 0)
    for node, pre in deps.items():
        for p in pre:
            succ[p].append(node)
            indeg[node] += 1
    heap = [v for v in nodes if indeg[v] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        v = heapq.heappop(heap)
        order.append(v)
        for w in succ[v]:
            indeg[w] -= 1
            if indeg[w] == 0:
                heapq.heappush(heap, w)
    if len(order) != len(nodes):
        # everything left over must be part of the cycle
        raise CycleError(sorted(nodes - set(order)))
    return order
