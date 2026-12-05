---
title: "Build your own key-value store in Python, step by step"
description: "A hands-on tutorial: build a key-value store in Python that survives a restart, using an append-only log, tombstones and compaction."
---

# Build your own key-value store, step by step

In this tutorial you'll write a small key-value store that remembers
everything even after your program stops and starts again. It's about 60
lines of plain Python: no libraries, just Python 3.10 or newer.

A Python dictionary is already a key-value store, but it lives in memory,
so it forgets everything when the program ends. The trick you'll use to
fix that is the same one behind real stores like Bitcask and Redis's
"append-only file": write every change down in a log, and replay the log
when you start up.

Make a new file called `kv_store.py` and build it up as you go.

## Step 1: Start with a Dictionary

The store keeps its data in an ordinary dictionary, the in-memory
phonebook. It also remembers the path of a log file, and if that file
already exists it replays it (you'll write `_replay` in step 3):

```python
import json
from pathlib import Path


class KVStore:
    """A tiny key-value store that writes every change to a log file."""

    def __init__(self, path):
        self.path = Path(path)
        self.data = {}
        if self.path.exists():
            self._replay()
```

## Step 2: Write Every Change Down First

Every time you set a value, add one line to the end of the log describing
the change, then update the dictionary. Writing to the log *first* means
that if the program crashes halfway, the change is either safely on disk
or never happened.

Each line is a little JSON note, and lines only ever get added to the
end, which is why it's called an append-only log:

<!-- fmt:off -->
```python
    def _append(self, entry):
        """Write one change to the end of the log."""
        with self.path.open("a") as log:
            log.write(json.dumps(entry) + "\n")
```
<!-- fmt:on -->

<!-- fmt:off -->
```python
    def set(self, key, value):
        """Store a value under a key, writing it to the log first."""
        self._append({"op": "set", "key": key, "value": value})
        self.data[key] = value

    def get(self, key, default=None):
        """Look up a key, or return the default if it isn't there."""
        return self.data.get(key, default)
```
<!-- fmt:on -->

## Step 3: Survive a Restart

When the store starts up, it reads the log from top to bottom and does
each change again, in order. Later notes overwrite earlier ones, so the
dictionary ends up exactly as it was when the program stopped:

<!-- fmt:off -->
```python
    def _replay(self):
        """Rebuild the dictionary by replaying every change in the log."""
        with self.path.open() as log:
            for line in log:
                entry = json.loads(line)
                if entry["op"] == "set":
                    self.data[entry["key"]] = entry["value"]
                else:
                    self.data.pop(entry["key"], None)
```
<!-- fmt:on -->

## Step 4: Deleting Needs a Note Too

You can't delete a key by just removing it from the dictionary: the next
time the store starts, replaying the log would bring it straight back.
So a delete is a change like any other, and gets its own note in the
log. Databases call that note a *tombstone*:

<!-- fmt:off -->
```python
    def delete(self, key):
        """Remove a key, leaving a note in the log so it stays deleted."""
        if key in self.data:
            self._append({"op": "delete", "key": key})
            del self.data[key]
```
<!-- fmt:on -->

Try four changes:

```python
store = KVStore("pets.log")
store.set("rex", "dog")
store.set("tom", "cat")
store.set("rex", "puppy")
store.delete("tom")
```

Open `pets.log` and you'll see one line per change:

```text
{"op": "set", "key": "rex", "value": "dog"}
{"op": "set", "key": "tom", "value": "cat"}
{"op": "set", "key": "rex", "value": "puppy"}
{"op": "delete", "key": "tom"}
```

## Step 5: Tidy the Log

The log only ever grows. Change the same key a thousand times and the log
has a thousand lines, even though only the last one matters, and
starting up gets slower and slower. The fix is *compaction*: write a
fresh log holding just the current values, then swap it in.

Writing to a temporary file and then replacing the old one means a crash
in the middle can't leave you with half a log:

<!-- fmt:off -->
```python
    def compact(self):
        """Rewrite the log so it holds only the current values."""
        temp = self.path.with_suffix(".tmp")
        with temp.open("w") as log:
            for key, value in self.data.items():
                log.write(json.dumps({"op": "set", "key": key, "value": value}) + "\n")
        temp.replace(self.path)
```
<!-- fmt:on -->

## The Whole Program

Here's everything together, with a demo at the bottom that writes some
changes, "restarts" by making a new store from the same file, then
compacts the log. Save it as `kv_store.py` and run `python kv_store.py`:

<!-- tutorial:program:start -->
```python
import json
from pathlib import Path


class KVStore:
    """A tiny key-value store that writes every change to a log file."""

    def __init__(self, path):
        self.path = Path(path)
        self.data = {}
        if self.path.exists():
            self._replay()

    def _append(self, entry):
        """Write one change to the end of the log."""
        with self.path.open("a") as log:
            log.write(json.dumps(entry) + "\n")

    def _replay(self):
        """Rebuild the dictionary by replaying every change in the log."""
        with self.path.open() as log:
            for line in log:
                entry = json.loads(line)
                if entry["op"] == "set":
                    self.data[entry["key"]] = entry["value"]
                else:
                    self.data.pop(entry["key"], None)

    def set(self, key, value):
        """Store a value under a key, writing it to the log first."""
        self._append({"op": "set", "key": key, "value": value})
        self.data[key] = value

    def get(self, key, default=None):
        """Look up a key, or return the default if it isn't there."""
        return self.data.get(key, default)

    def delete(self, key):
        """Remove a key, leaving a note in the log so it stays deleted."""
        if key in self.data:
            self._append({"op": "delete", "key": key})
            del self.data[key]

    def compact(self):
        """Rewrite the log so it holds only the current values."""
        temp = self.path.with_suffix(".tmp")
        with temp.open("w") as log:
            for key, value in self.data.items():
                log.write(json.dumps({"op": "set", "key": key, "value": value}) + "\n")
        temp.replace(self.path)


if __name__ == "__main__":
    Path("pets.log").unlink(missing_ok=True)

    store = KVStore("pets.log")
    store.set("rex", "dog")
    store.set("tom", "cat")
    store.set("rex", "puppy")
    store.delete("tom")

    store = KVStore("pets.log")  # Pretend the program stopped and started again.
    print("rex is a", store.get("rex"))
    print("tom is", store.get("tom", "gone"))

    print(len(Path("pets.log").read_text().splitlines()), "lines in the log")
    store.compact()
    print(len(Path("pets.log").read_text().splitlines()), "line after compacting")
    print(Path("pets.log").read_text(), end="")
```
<!-- tutorial:program:end -->

<!-- tutorial:output:start -->
```text
rex is a puppy
tom is gone
4 lines in the log
1 line after compacting
{"op": "set", "key": "rex", "value": "puppy"}
```
<!-- tutorial:output:end -->

The second store had never seen any of those `set` calls, yet it knew rex
was now a puppy and tom was gone, all by replaying the log. Compaction
then squashed four lines down to the one that still matters.

## Make It Better

Your store works, but real ones handle a lot more. PyKV, the full project
these docs describe, shows several of the next steps:

- Save a snapshot instead of a diary. PyKV saves the whole store as one
  JSON file, like a photo of a half-finished jigsaw, rather than a log of
  every move. Compare the two in [persistence](concepts/persistence.md).
- Make keys expire. Give each value a use-by date and treat it as gone
  once it passes. See [TTL](concepts/ttl.md).
- Keep track of types. JSON turns some Python values into others, so a
  real store records what each value was. See [data types](concepts/types.md).
- Stay correct with many threads. Two threads adding to the same counter
  can lose an update. See [atomic counters](concepts/counters.md).

Or install PyKV and compare it with yours: `pip install fromscratch-pykv`.

<!-- series:next-tutorial:start -->
## What's Next

Want to go deeper? The [PyKV docs](index.md) explain every idea from this tutorial in more detail and show what the full project can do.

Next tutorial: [PyDocDB](https://robcox2910.github.io/pydoc-db/tutorial/): you'll build a folder of trading-card documents you can search MongoDB-style, update and save to a file.

Or pick any other tutorial from the [Build It Yourself](https://robcox2910.github.io/tutorials/) page. Each one stands on its own, so you can start wherever you like.
<!-- series:next-tutorial:end -->
