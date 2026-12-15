# Build order with cycle reporting

Implement:

```python
class CycleError(ValueError):
    def __init__(self, nodes: list[str]): ...   # must store the list as self.nodes

def build_order(deps: dict[str, list[str]]) -> list[str]:
```

`deps[x]` lists the prerequisites of `x`: every prerequisite must come **before** `x` in the
order. Any string that appears only inside a prerequisite list is also a node (with no
prerequisites). Prerequisite lists may contain duplicates. A node may list itself.

- If an order exists, return the **lexicographically smallest** one (compare the lists of
  strings element by element using normal Python string comparison). It contains every node
  exactly once.
- If no order exists, raise `CycleError(nodes)` where `nodes` is the **sorted** list of every node
  that lies on at least one cycle, that is, every node `v` from which there is a path of one or
  more edges back to `v` (a node that lists itself counts). Nodes that only depend on a cycle,
  or that a cycle depends on, are **not** included.

`CycleError` must be defined in your module, subclass `ValueError`, and expose `.nodes`.

Examples:

```python
build_order({"b": ["a"], "c": ["a"]})          == ["a", "b", "c"]
build_order({"a": ["c"], "b": []})             == ["b", "c", "a"]
build_order({"a": ["b"], "b": ["a"], "c": ["a"]})   # raises CycleError, .nodes == ["a", "b"]
```

The graph can have up to 200,000 nodes and 400,000 edges, including chains 100,000 nodes long.
