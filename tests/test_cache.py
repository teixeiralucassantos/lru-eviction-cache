import pytest

from lru_eviction_cache import LRUCache


class TestConstruction:
    def test_non_positive_capacity_raises(self):
        with pytest.raises(ValueError):
            LRUCache(0)


class TestBasicOperations:
    def test_put_then_get(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        assert cache.get("a") == 1

    def test_get_missing_key_returns_default(self):
        cache = LRUCache(2)
        assert cache.get("missing") is None
        assert cache.get("missing", "fallback") == "fallback"

    def test_contains(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        assert "a" in cache
        assert "b" not in cache

    def test_len_reflects_current_size(self):
        cache = LRUCache(3)
        cache.put("a", 1)
        cache.put("b", 2)
        assert len(cache) == 2

    def test_updating_an_existing_key_changes_its_value(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("a", 99)
        assert cache.get("a") == 99

    def test_updating_an_existing_key_does_not_grow_the_cache(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("a", 2)
        assert len(cache) == 1


class TestEviction:
    def test_exceeding_capacity_evicts_the_least_recently_used_key(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.put("c", 3)  # a was never touched again - a is LRU
        assert "a" not in cache
        assert "b" in cache
        assert "c" in cache

    def test_a_get_marks_a_key_as_recently_used_protecting_it_from_eviction(self):
        """The central correctness property of LRU: reading a key
        is itself a 'use' that moves it to the front, so it survives
        an eviction that would otherwise have claimed it."""
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.get("a")  # a is now more recently used than b
        cache.put("c", 3)  # b, not a, should be evicted
        assert "a" in cache
        assert "b" not in cache

    def test_updating_an_existing_key_also_marks_it_as_recently_used(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.put("a", 99)  # refreshes a's recency
        cache.put("c", 3)  # b should be evicted, not a
        assert "a" in cache
        assert "b" not in cache

    def test_capacity_of_one_always_evicts_the_previous_single_entry(self):
        cache = LRUCache(1)
        cache.put("a", 1)
        cache.put("b", 2)
        assert "a" not in cache
        assert cache.get("b") == 2


class TestPeek:
    def test_peek_returns_the_value_without_error(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        assert cache.peek("a") == 1

    def test_peek_does_not_affect_eviction_order(self):
        """Peeking at a key must NOT protect it from eviction the
        way get() does - it is a read with no side effect on
        recency, by design."""
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.peek("a")  # must NOT refresh a's recency
        cache.put("c", 3)  # a is still LRU and should be evicted
        assert "a" not in cache
        assert "b" in cache

    def test_peek_missing_key_returns_default(self):
        cache = LRUCache(2)
        assert cache.peek("missing", "fallback") == "fallback"


class TestKeysByRecency:
    def test_most_recently_used_is_listed_first(self):
        cache = LRUCache(3)
        cache.put("x", 1)
        cache.put("y", 2)
        cache.put("z", 3)
        assert cache.keys_by_recency() == ["z", "y", "x"]

    def test_a_get_reorders_the_recency_list(self):
        cache = LRUCache(3)
        cache.put("x", 1)
        cache.put("y", 2)
        cache.put("z", 3)
        cache.get("x")
        assert cache.keys_by_recency() == ["x", "z", "y"]

    def test_recency_list_length_matches_cache_size_even_after_eviction(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.put("c", 3)
        assert len(cache.keys_by_recency()) == 2
