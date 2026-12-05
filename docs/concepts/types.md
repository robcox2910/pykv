---
title: "Data types: what a key-value store can hold"
description: "Which Python values PyKV can store, how each one is labelled so it can be saved as JSON, and why tuples and sets are refused."
---

# Data Types

## The Backpack Analogy

Imagine a backpack where you can store different things:

| Python Type | Analogy | Example |
|-------------|---------|---------|
| `str` | A book (text) | `"Hello, world!"` |
| `int` | A calculator showing a whole number | `42` |
| `float` | A calculator showing a decimal | `3.14` |
| `bool` | A light switch (on/off) | `True` or `False` |
| `None` | An empty pocket | `None` |
| `list` | A shopping list | `["milk", "bread"]` |
| `dict` | A mini-phonebook | `{"name": "Alice"}` |

## Storing Different Types

Unlike some key-value stores that only handle strings, PyKV can store all these types natively:

```python
from pykv import BasicStore

store = BasicStore()

store.set("name", "Alice")                    # string
store.set("age", 13)                          # integer
store.set("gpa", 3.95)                        # float
store.set("enrolled", True)                   # boolean
store.set("nickname", None)                   # None
store.set("hobbies", ["coding", "gaming"])    # list
store.set("grades", {"math": 95, "sci": 88}) # dictionary
```

## Serialisation: How Values Get Saved

Serialisation means turning a value into text (or bytes) so it can be
written to a file, then turned back later. When you save your store to
disk, each value is wrapped in a labelled box:

```json
{
  "name": {
    "type": "str",
    "data": "Alice"
  },
  "age": {
    "type": "int",
    "data": 13
  }
}
```

The "type" label tells PyKV how to unpack the value later -- like writing "FRAGILE" on a shipping box so the delivery person knows to handle it carefully.

## What You Cannot Store

PyKV supports the most common types. You cannot store:

- Custom objects (like your own classes)
- Sets
- Tuples (use lists instead)
- Functions
- A dict whose keys aren't strings

The rule reaches inside lists and dicts too: every piece of a value must be
one of the supported types, however deep it's tucked away. That's because
saving writes your store as JSON (a plain-text way of writing down data), and JSON has no tuples or sets and only
allows string keys. A tuple inside a list would come back from disk as a
list, so PyKV refuses it rather than change your data behind your back.

`set` checks the value before storing it. If anything inside can't be
saved, it raises a `SerializationError` that says what and where, and the
store stays as it was:

```python
from pykv import BasicStore
from pykv.errors import SerializationError

store = BasicStore()

for key, value in [
    ("point", (1, 2)),
    ("points", [(1, 2), (3, 4)]),
    ("scores", {1: "a", 2: "b"}),
    ("team", {"names": ["Alice", {"Bob"}]}),
]:
    try:
        store.set(key, value)
    except SerializationError as e:
        print(e)

print(store.keys())
```

Output:

```
Cannot store a value of type 'tuple'. Supported types: str, int, float, list, dict, bool, NoneType
Cannot store a value of type 'tuple' at [0]. Supported types: str, int, float, list, dict, bool, NoneType
Cannot store a dict with key 1: keys must be strings. Supported types: str, int, float, list, dict, bool, NoneType
Cannot store a value of type 'set' at ['names'][1]. Supported types: str, int, float, list, dict, bool, NoneType
[]
```

The `at ['names'][1]` part is the path to the bad piece: inside the
`"names"` key, at position 1. `TTLStore.set`, `Namespace.set` and
`batch_set` make the same check (`batch_set` checks every value before
writing any of them), so whatever is in a store can always be saved.

## What's Next

Next: saving your store to a file. Head to [Persistence](persistence.md).
