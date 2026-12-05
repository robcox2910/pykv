---
title: "Build your own key-value store in Python"
description: "How a key-value store works, built from scratch in Python: get and set, expiring keys, saving to disk, namespaces and atomic counters, explained simply."
---

# PyKV: Build Your Own Key-Value Store in Python

A key-value store is like a phonebook: you look up a name (the key) and
find the number written next to it (the value). PyKV is a key-value store
built from scratch, so you can see how each part works.

## What You'll Learn

- How a store saves a value under a name and finds it again.
- How keys can expire on their own after a set time.
- How a store is saved to a file and loaded back after a restart.
- How namespaces keep keys tidy in folders.
- How a lock stops two threads from losing each other's updates.
- How wildcard patterns find keys by their shape.

## Where to Start

1. Build one yourself first: the [step-by-step tutorial](tutorial.md) has
   you write a key-value store that survives a restart, in about 60 lines
   of plain Python.
2. Then read [Basics: Get, Set, Delete](concepts/basics.md) to meet
   PyKV's own store.
3. After that, follow the menu in order. Each page builds on the one
   before.

## Install

You need Python 3.14 or newer. Install PyKV with pip, Python's tool for
installing packages, which comes with Python:

```bash
pip install fromscratch-pykv
```

PyKV is a library, so there's no command to run. Try the
[Quick Start](#quick-start) below in a Python file instead.

Or get the whole series at once with `pip install fromscratch-pystack`.
To read the code or run the tests, clone it from
[GitHub](https://github.com/robcox2910/pykv) and install
[uv](https://docs.astral.sh/uv/getting-started/installation/), then run
`uv sync --all-extras` and `uv run pytest` inside the folder.

## The Phonebook Analogy

Imagine you have a phonebook. You look up someone's **name** (the key) and find their **phone number** (the value). That's exactly what a key-value store does -- it lets you store pieces of information and look them up by name, super fast.

```
Name (Key)      →  Phone Number (Value)
─────────────────────────────────────────
"Alice"         →  "555-0101"
"Bob"           →  "555-0202"
"Charlie"       →  "555-0303"
```

## Why Do We Need Key-Value Stores?

In the real world, key-value stores power some of the biggest apps:

- **Gaming**: Store player scores, inventory, and session data
- **Social media**: Cache user profiles so pages load instantly
- **Shopping**: Keep track of what's in your cart
- **Chat apps**: Store who's online right now

They're incredibly fast because looking up a key is like opening a book directly to the right page -- you don't have to read every page to find what you want.

## What Can PyKV Do?

PyKV is your own key-value store, built from scratch! Here's what it can do:

| Feature | What It Does | Real-World Example |
|---------|-------------|-------------------|
| **BasicStore** | Store and retrieve data | A phonebook |
| **TTL** | Data that expires | Milk with an expiration date |
| **Namespaces** | Organise keys into groups | Folders in a filing cabinet |
| **Batch Ops** | Work with many keys at once | A grocery shopping list |
| **Counters** | Counting that stays right when several parts of a program count at once | A tally/click counter |
| **Patterns** | Search for keys by pattern | Finding files on your computer |
| **Persistence** | Save to disk | Writing in your notebook |

## Quick Start

```python
from pykv import BasicStore

# Create a new store
store = BasicStore()

# Store some data
store.set("player_name", "Alice")
store.set("high_score", 9001)
store.set("inventory", ["sword", "shield", "potion"])

# Look it up later
print(store.get("player_name"))   # Alice
print(store.get("high_score"))    # 9001
print(store.get("inventory"))     # ['sword', 'shield', 'potion']
```

## The Concepts in Order

1. [Basics](concepts/basics.md): get, set, delete
2. [TTL](concepts/ttl.md): keys that expire
3. [Data Types](concepts/types.md): what you can store
4. [Persistence](concepts/persistence.md): saving to disk
5. [Namespaces](concepts/namespaces.md): organising keys into folders
6. [Batch Operations](concepts/batch.md): working with many keys at once
7. [Atomic Counters](concepts/counters.md): counting safely with threads
8. [Pattern Matching](concepts/patterns.md): finding keys with wildcards

Then [Property Testing](property-testing.md) shows how PyKV checks all of
this works for any input.

This project is part of the [From scratch in Python](https://robcox2910.github.io/) series.
