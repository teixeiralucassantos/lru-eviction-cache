# lru-eviction-cache

An LRU (least-recently-used) eviction cache built entirely from
scratch with a doubly linked list plus a dict - not
`functools.lru_cache`, not `collections.OrderedDict`. The dict gives
O(1) key lookup; the linked list gives O(1) reordering on every
access and O(1) removal of whichever entry sits at the back once the
cache is full.

## Decisions worth knowing

- **Sentinel head/tail nodes remove every "is this the first or last
  real node?" special case** from the linking logic. The
  most-recently-used end always sits right after the head sentinel;
  the least-recently-used end always sits right before the tail
  sentinel - no `if node is None` branching needed anywhere in
  `_unlink`/`_insert_at_front`.
- **`peek()` exists alongside `get()` specifically so inspecting the
  cache never changes what gets evicted next.** `get()` is a "use"
  that moves a key to the front by design; `peek()` is a pure read
  with no side effect on recency - useful for introspection and
  tests without disturbing the very ordering being tested.
- **Updating an existing key's value also refreshes its recency.**
  A `put()` on a key that's already cached moves it to the front just
  like a `get()` would, since writing a value is itself a "use" of
  that key, not something separate from reading it.

## Usage

```python
from lru_eviction_cache import LRUCache

cache = LRUCache(capacity=2)
cache.put("a", 1)
cache.put("b", 2)
cache.get("a")       # "a" is now most recently used
cache.put("c", 3)    # evicts "b" (the true LRU entry), not "a"
```

## Tests

`pytest` (17 tests) plus an end-to-end demo: a page-render cache
simulation confirming the right entry gets evicted under realistic
mixed hit/miss traffic, and a 20-round churn test confirming a
repeatedly accessed "hot" entry survives while everything else
cycles through the other slot.

- `test_a_get_marks_a_key_as_recently_used_protecting_it_from_eviction`
  and `test_peek_does_not_affect_eviction_order` are the direct
  regression coverage for the central `get`-touches/`peek`-doesn't
  distinction this cache's whole design rests on.
- The demo's 20-round churn test is a stronger, longer-running
  version of that same property.

## Known limitations

- Not thread-safe: concurrent `get`/`put` calls from multiple threads
  could race on the shared dict and linked-list pointers, with no
  lock guarding them.
- `capacity` is fixed at construction time; there is no way to grow
  or shrink an existing cache without creating a new one.
- `keys_by_recency()` walks the full linked list and is meant for
  introspection and testing, not as a hot-path operation on a large
  cache.
