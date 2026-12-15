import heapq


class CycleError(ValueError):
    def __init__(self, nodes):
        super().__init__(f"dependency cycle through: {', '.join(nodes)}")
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
    if len(order) == len(nodes):
        return order
    raise CycleError(sorted(_on_cycle(nodes, succ)))


def _on_cycle(nodes, succ):
    """Nodes in a strongly connected component of size > 1, or with a self-loop (Kosaraju, iterative)."""
    pred = {v: [] for v in nodes}
    for v in nodes:
        for w in succ[v]:
            pred[w].append(v)
    seen, finish = set(), []
    for root in nodes:
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(succ[root]))]
        while stack:
            v, it = stack[-1]
            for w in it:
                if w not in seen:
                    seen.add(w)
                    stack.append((w, iter(succ[w])))
                    break
            else:
                stack.pop()
                finish.append(v)
    comp = {}
    result = set()
    for root in reversed(finish):
        if root in comp:
            continue
        members = [root]
        comp[root] = root
        stack = [root]
        while stack:
            v = stack.pop()
            for w in pred[v]:
                if w not in comp:
                    comp[w] = root
                    members.append(w)
                    stack.append(w)
        if len(members) > 1:
            result.update(members)
    for v in nodes:
        if v in succ[v]:
            result.add(v)
    return result
