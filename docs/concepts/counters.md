---
title: "Atomic counters: counting safely with threads"
description: "What a race condition is, and how PyKV's AtomicCounter uses the store's lock so no click is lost when many threads count at once."
---

# Atomic Counters: Thread-Safe Counting

## The Tally Counter Analogy

Have you seen those clicky tally counters that bouncers use to count people entering a venue? Every click adds exactly 1 to the count. Even if two bouncers click at the exact same time, the counter never gets confused -- each click is a single, unbreakable action.

That's what "atomic" means in programming: an operation that cannot be interrupted or corrupted, even when multiple things happen at the same time.

## The Problem Without Atomic Operations

Imagine two threads (workers) both trying to increment the same counter:

```
Counter = 5

Thread A reads: 5          Thread B reads: 5
Thread A writes: 6         Thread B writes: 6  (should be 7!)
```

Both threads read 5 and wrote 6, so we lost an increment! The counter should be 7 but it's only 6. This is called a **race condition**.

## Using AtomicCounter

```python
from pykv import BasicStore, AtomicCounter

store = BasicStore()
counter = AtomicCounter(store)

# Increment (starts at 0 if the key doesn't exist)
counter.increment("visitors")     # Returns 1
counter.increment("visitors")     # Returns 2
counter.increment("visitors", 5)  # Returns 7 (add 5 at once)

# Decrement
counter.decrement("visitors")     # Returns 6
counter.decrement("visitors", 3)  # Returns 3

# Check current value
counter.get_value("visitors")     # 3

# Reset to zero
counter.reset("visitors")
counter.get_value("visitors")     # 0
```

## Thread Safety

A lock is like a talking stick: only the thread holding it may change the
count, and the others wait their turn. `AtomicCounter` doesn't keep a lock
of its own. It borrows the store's lock (`store.lock`) and holds it while
it reads the number, adds to it and writes it back. Because every counter
on the same store borrows the same lock, it doesn't matter whether your
threads share one `AtomicCounter` or each make their own:

```python
import threading

from pykv import AtomicCounter, BasicStore

store = BasicStore()


def count_clicks():
    counter = AtomicCounter(store)  # each thread makes its own counter
    for _ in range(1000):
        counter.increment("clicks")


# Run 4 threads simultaneously
threads = [threading.Thread(target=count_clicks) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()

print(store.get("clicks"))
```

Output:

```
4000
```

The store's lock is re-entrant, which means the thread holding it can take
it again without waiting on itself. That's why a counter can call
`store.get` and `store.set` (which take the lock too) while it already holds
it. You can borrow the lock yourself to make your own few steps happen as
one unbreakable action:

```python
from pykv import BasicStore

store = BasicStore()
with store.lock:
    store.set("score", store.get_or_default("score", 0) + 1)
print(store.get("score"))
```

Output:

```
1
```

## Use Cases

- **Page view counters**: Track how many times a page is visited
- **Rate limiting**: Count requests per minute
- **Game scores**: Safely update scores from multiple sources
- **Inventory**: Track stock levels with concurrent updates

## What's Next

Next: finding keys with wildcards. Head to [Pattern Matching](patterns.md).
