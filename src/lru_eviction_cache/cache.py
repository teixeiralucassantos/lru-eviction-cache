"""An LRU (least-recently-used) eviction cache, built from scratch
with a doubly linked list plus a dict (not `functools.lru_cache` or
`collections.OrderedDict`): the dict gives O(1) key lookup, and the
linked list gives O(1) reordering to the front on every access and
O(1) removal of whichever node sits at the back when the cache is
full - this is the textbook combination that makes LRU eviction
cheap at any cache size."""

from __future__ import annotations

from typing import Any, Generic, TypeVar

__all__ = ["LRUCache"]

K = TypeVar("K")
V = TypeVar("V")


class _Node:
    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key: Any = None, value: Any = None) -> None:
        self.key = key
        self.value = value
        self.prev: "_Node | None" = None
        self.next: "_Node | None" = None


class LRUCache(Generic[K, V]):
    def __init__(self, capacity: int) -> None:
        if capacity < 1:
            raise ValueError("capacity must be at least 1")

        self.capacity = capacity
        self._nodes: dict[K, _Node] = {}

        # Sentinel head/tail nodes remove every "is this the first
        # or last real node?" special case from the linking logic -
        # the most-recently-used end is right after _head, and the
        # least-recently-used end is right before _tail.
        self._head = _Node()
        self._tail = _Node()
        self._head.next = self._tail
        self._tail.prev = self._head

    def __len__(self) -> int:
        return len(self._nodes)

    def __contains__(self, key: K) -> bool:
        return key in self._nodes

    def _unlink(self, node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def _insert_at_front(self, node: _Node) -> None:
        node.prev = self._head
        node.next = self._head.next
        self._head.next.prev = node
        self._head.next = node

    def _move_to_front(self, node: _Node) -> None:
        self._unlink(node)
        self._insert_at_front(node)

    def get(self, key: K, default: V | None = None) -> V | None:
        node = self._nodes.get(key)
        if node is None:
            return default
        self._move_to_front(node)
        return node.value

    def put(self, key: K, value: V) -> None:
        existing = self._nodes.get(key)
        if existing is not None:
            existing.value = value
            self._move_to_front(existing)
            return

        if len(self._nodes) >= self.capacity:
            # The node right before the tail sentinel is the least
            # recently used - evicted to make room before the new
            # entry is inserted.
            lru_node = self._tail.prev
            self._unlink(lru_node)
            del self._nodes[lru_node.key]

        node = _Node(key, value)
        self._nodes[key] = node
        self._insert_at_front(node)

    def peek(self, key: K, default: V | None = None) -> V | None:
        """Like `get`, but does not count as a use - the key's
        recency is left completely unchanged. Useful for inspecting
        the cache (as this project's tests and demo do) without the
        act of looking disturbing what would be evicted next."""
        node = self._nodes.get(key)
        return node.value if node is not None else default

    def keys_by_recency(self) -> list[K]:
        """Most-recently-used first - exposed mainly for testing and
        introspection, not meant to be a hot-path operation."""
        result = []
        node = self._head.next
        while node is not self._tail:
            result.append(node.key)
            node = node.next
        return result
