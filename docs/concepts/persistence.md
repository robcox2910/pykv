---
title: "Persistence: saving a key-value store to disk"
description: "How PyKV saves a store to a JSON file and loads it back, and how it writes the file safely so a crash never leaves half a save."
---

# Persistence: Saving to Disk

## The Notebook Analogy

Imagine you're working on a jigsaw puzzle all afternoon. When it's time for dinner, you take a photo of your progress so you can pick up exactly where you left off tomorrow. That's what persistence does -- it saves your key-value store to a file so nothing is lost when your program stops.

Without persistence, your data lives only in memory (RAM, random-access memory). When the program ends, poof -- everything disappears, like a dream you can't remember.

## Saving Your Store

```python
from pykv import BasicStore, save_store

store = BasicStore()
store.set("player", "Alice")
store.set("score", 9001)
store.set("inventory", ["sword", "potion"])

# Save everything to a file
save_store(store, "game_save.json")
```

This creates a JSON file. JSON (JavaScript Object Notation) is a
plain-text way of writing down data, so you can even open the file in a
text editor:

```json
{
  "player": {
    "type": "str",
    "data": "Alice"
  },
  "score": {
    "type": "int",
    "data": 9001
  },
  "inventory": {
    "type": "list",
    "data": [
      "sword",
      "potion"
    ]
  }
}
```

## Loading Your Store

```python
from pykv import load_store

# Load everything back
store = load_store("game_save.json")

print(store.get("player"))     # Alice
print(store.get("score"))      # 9001
print(store.get("inventory"))  # ['sword', 'potion']
```

## Error Handling

Things can go wrong with files. PyKV gives you clear errors:

```python
from pykv import load_store
from pykv.errors import PersistenceError

try:
    store = load_store("missing_file.json")
except PersistenceError as e:
    print(f"Oops: {e}")  # "Failed to load store from missing_file.json: ..."
```

## What About TTLStore?

Persistence only works with a `BasicStore`. If you try to `save_store` a
`TTLStore`, you get a clear `PersistenceError` instead of silently losing
your expiration timers:

```python
from pykv import TTLStore, save_store
from pykv.errors import PersistenceError

ttl_store = TTLStore()
ttl_store.set("session", "abc123", ttl=60.0)

try:
    save_store(ttl_store, "session.json")
except PersistenceError as e:
    print(e)  # Cannot save a TTLStore: its expiration timers cannot be persisted...
```

Why not just save the values? Because a TTL timer is measured with a
stopwatch-style clock (`time.monotonic()`) whose readings only make sense
inside the program run that took them. Saving the timer to disk would be
meaningless after a restart, so PyKV refuses rather than
quietly saving the values and dropping every timer.

Teaching a TTLStore to save and restore its timers -- by writing down the
*seconds remaining* for each key and recounting them on load -- is a great
exercise to try yourself!

## Tips

- **Save often**: Call `save_store` after important changes
- **Use meaningful filenames**: `user_data.json` is better than `data.json`
- **JSON is human-readable**: You can inspect your saved data with any text editor

## Saving Safely

The simple way to save -- wipe the file, then write it out again -- has a
nasty problem: if the computer crashes halfway through, you're left with half
a file, and your data is gone.

So saving works like a careful student copying out their homework:

1. Write the new version on a **fresh sheet** -- a temporary file right next
   to the real one.
2. Make sure the **ink is dry** -- `fsync` pushes the bytes out of the
   computer's memory and onto the disk.
3. **Swap** the fresh sheet in for the old one in a single instant step.

At every moment there's a complete file: the old one or the new one, never
half of each. Many real programs save files this way; Redis, for example,
writes its snapshot file like this.
The code lives in `atomic.py`.

## What's Next

Next: keeping keys tidy in folders. Head to [Namespaces](namespaces.md).
