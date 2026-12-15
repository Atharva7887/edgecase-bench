import itertools
import random

import pytest

import solution
from solution import CycleError, build_order


def _graph(deps):
    nodes = set(deps)
    for pre in deps.values():
        nodes.update(pre)
    edges = {v: set() for v in nodes}  # prerequisite -> dependent
    for node, pre in deps.items():
        for p in pre:
            edges[p].add(node)
    return nodes, edges


def oracle_cycle_nodes(deps):
    nodes, edges = _graph(deps)
    out = []
    for v in nodes:
        seen, stack = set(), list(edges[v])
        while stack:
            w = stack.pop()
            if w == v:
                out.append(v)
                break
            if w not in seen:
                seen.add(w)
                stack.extend(edges[w])
    return sorted(out)


def oracle_order(deps):
    nodes, edges = _graph(deps)
    for perm in itertools.permutations(sorted(nodes)):
        pos = {v: i for i, v in enumerate(perm)}
        if all(pos[p] < pos[d] for p in nodes for d in edges[p]):
            return list(perm)
    return None


def test_cycle_error_type():
    assert issubclass(CycleError, ValueError)
    assert CycleError(["x"]).nodes == ["x"]


@pytest.mark.parametrize("deps,expected", [
    ({"b": ["a"], "c": ["a"]}, ["a", "b", "c"]),
    ({"a": ["c"], "b": []}, ["b", "c", "a"]),
    ({}, []),
    ({"x": []}, ["x"]),
    ({"z": ["y", "y", "y"]}, ["y", "z"]),
    ({"b": [], "a": ["b"], "c": []}, ["b", "a", "c"]),
    ({"d": ["b", "c"], "b": ["a"], "c": ["a"], "a": []}, ["a", "b", "c", "d"]),
    ({"B": [], "a": [], "A": ["a"]}, ["B", "a", "A"]),
    ({"10": [], "9": [], "2": ["10"]}, ["10", "2", "9"]),
])
def test_orders(deps, expected):
    assert build_order(deps) == expected


def test_smallest_order_needs_priority_queue():
    # DFS / FIFO orders are valid but not smallest here
    deps = {"c": ["b"], "b": [], "a": ["d"], "d": []}
    assert build_order(deps) == ["b", "c", "d", "a"]


def _cycle_nodes(deps):
    with pytest.raises(CycleError) as info:
        build_order(deps)
    assert isinstance(info.value, ValueError)
    return info.value.nodes


def test_simple_cycle():
    assert _cycle_nodes({"a": ["b"], "b": ["a"], "c": ["a"]}) == ["a", "b"]


def test_self_loop():
    assert _cycle_nodes({"a": ["a"], "b": ["a"]}) == ["a"]


def test_downstream_and_upstream_nodes_excluded():
    deps = {"x": ["y"], "y": ["z"], "z": ["x"], "up": [], "x2": ["x"], "down": ["x2"]}
    deps["y"] = ["z", "up"]
    assert _cycle_nodes(deps) == ["x", "y", "z"]


def test_two_separate_cycles_and_bridge():
    deps = {"a": ["b"], "b": ["a"], "c": ["a", "d"], "d": ["e"], "e": ["d"], "f": ["c"]}
    assert _cycle_nodes(deps) == ["a", "b", "d", "e"]


def test_cycle_nodes_sorted():
    assert _cycle_nodes({"q": ["p"], "p": ["m"], "m": ["q"]}) == ["m", "p", "q"]


def _random_deps(rng, n, p):
    names = [f"n{i}" for i in range(n)]
    deps = {}
    for v in names:
        if rng.random() < 0.8:
            deps[v] = [w for w in names if rng.random() < p]
    return deps


def test_random_small_against_oracle():
    rng = random.Random(5)
    for _ in range(400):
        deps = _random_deps(rng, rng.randint(1, 6), 0.25)
        cyc = oracle_cycle_nodes(deps)
        if cyc:
            assert _cycle_nodes(deps) == cyc, deps
        else:
            assert build_order(deps) == oracle_order(deps), deps


def test_long_chain_no_recursion_error():
    n = 100_000
    deps = {f"v{i:06d}": [f"v{i - 1:06d}"] for i in range(1, n)}
    order = build_order(deps)
    assert order == [f"v{i:06d}" for i in range(n)]


def test_long_cycle_with_tail_no_recursion_error():
    n = 100_000
    deps = {f"v{i:06d}": [f"v{i - 1:06d}"] for i in range(1, n)}
    deps["v000000"] = [f"v{n // 2:06d}"]  # cycle v0 .. v50000, tail v50001 .. v99999
    deps["w"] = ["v099999"]
    assert _cycle_nodes(deps) == [f"v{i:06d}" for i in range(n // 2 + 1)]


def test_large_random_dag():
    rng = random.Random(11)
    n = 200_000
    names = [f"k{rng.getrandbits(48):012x}" for _ in range(n)]
    deps = {}
    for i in range(1, n):
        deps[names[i]] = [names[rng.randrange(i)], names[rng.randrange(i)]]
    order = build_order(deps)
    pos = {v: i for i, v in enumerate(order)}
    assert len(order) == len(set(names))
    assert all(pos[p] < pos[v] for v, pre in deps.items() for p in pre)
