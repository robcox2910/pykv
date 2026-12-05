"""Property-based tests -- rules that must hold for *every* input.

An ordinary test checks one example someone thought of: "save a store
holding ``name -> Alice``, load it back, and ``name`` is still Alice". A
property test states a rule instead, such as "whatever is in the store,
loading the save file gives back exactly that", and lets Hypothesis invent
hundreds of stores to try to break it. If one breaks the rule, Hypothesis
*shrinks* it down to the smallest input that still fails, and shows you that.

Each test below says its rule in plain English in its docstring. The
strategies at the top are recipes for making random inputs; each one is
named for what it makes.

The step-by-step check of ``BasicStore`` against a plain dict lives in
``tests/test_model.py``. See ``docs/property-testing.md`` for the walk-through.
"""

import json
import tempfile
from pathlib import Path
from typing import cast

from hypothesis import given
from hypothesis import strategies as st

from pykv.errors import PersistenceError
from pykv.persistence import load_store, save_store
from pykv.store import BasicStore
from pykv.types import StorableValue
from tests.strategies import MOST_PIECES_PER_VALUE, any_keys, any_values, lists_and_dicts_of

# --- Strategies: recipes for random inputs -----------------------------------
# any_keys(), any_values() and lists_and_dicts_of() live in tests/strategies.py,
# shared with the model check.


def store_contents() -> st.SearchStrategy[dict[str, StorableValue]]:
    """Make everything one store might hold: any keys, each with any value."""
    return st.dictionaries(any_keys(), any_values())


def any_bytes() -> st.SearchStrategy[bytes]:
    """Make any run of raw bytes, including the empty one and ones that aren't text."""
    return st.binary()


def any_json() -> st.SearchStrategy[object]:
    """Make any JSON document at all, whether or not it looks like a saved store."""
    return st.recursive(
        st.one_of(st.none(), st.booleans(), st.integers(), st.floats(), st.text()),
        lists_and_dicts_of,
        max_leaves=MOST_PIECES_PER_VALUE,
    )


# --- Helpers -----------------------------------------------------------------


def store_holding(contents: dict[str, StorableValue]) -> BasicStore:
    """Return a new BasicStore with every key in ``contents`` set to its value."""
    store = BasicStore()
    for key, value in contents.items():
        store.set(key, value)
    return store


def load_or_refuse(path: Path) -> None:
    """Load the store at ``path``, accepting only a PersistenceError refusal.

    A PersistenceError is caught and ignored: refusing a bad file is fine. Any
    *other* exception escapes and fails the test, and that is the whole check.
    """
    try:
        load_store(path)
    except PersistenceError:
        return


# --- Save and load: whatever you hand in comes back --------------------------


@given(contents=store_contents())
def test_save_then_load_gives_back_the_same_store(contents: dict[str, StorableValue]) -> None:
    """Loading a saved store gives back exactly the same keys, values and types."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "store.json"
        save_store(store_holding(contents), path)
        loaded = load_store(path).to_dict()
    assert loaded == contents
    # ``==`` thinks True == 1 == 1.0, even inside lists and dicts, so a store
    # that loaded ``[True]`` as ``[1]`` would pass it. ``repr`` writes True as
    # ``True`` and 1.0 as ``1.0``, so it also checks every type, at every depth.
    assert repr(loaded) == repr(contents)


# --- Loading junk: a bad save file is refused, never a crash ------------------


@given(junk=any_bytes())
def test_any_bytes_on_disk_load_or_raise_persistence_error(junk: bytes) -> None:
    """Whatever bytes are in the file, loading gives a store or a PersistenceError, never another error."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "store.json"
        path.write_bytes(junk)
        load_or_refuse(path)


@given(document=any_json())
def test_any_json_on_disk_load_or_raise_persistence_error(document: object) -> None:
    """Whatever JSON is in the file, loading gives a store or a PersistenceError, never another error."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "store.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        load_or_refuse(path)


# --- Private copies: changes outside the store never reach inside -----------


def spoil(value: object) -> None:
    """Change every list and dict inside ``value`` in place, adding a piece that can't be saved."""
    if isinstance(value, list):
        items = cast("list[object]", value)
        for item in items:
            spoil(item)
        items.append({"not saveable"})
    elif isinstance(value, dict):
        entries = cast("dict[object, object]", value)
        for item in entries.values():
            spoil(item)
        entries[0] = {"not saveable"}


@given(key=any_keys(), value=any_values())
def test_changing_values_outside_the_store_never_changes_it(key: str, value: StorableValue) -> None:
    """Spoiling the value you set, or the value you got, leaves the stored value as it was."""
    store = BasicStore()
    store.set(key, value)
    before = repr(store.get(key))
    spoil(value)
    spoil(store.get(key))
    assert repr(store.get(key)) == before
    with tempfile.TemporaryDirectory() as folder:
        save_store(store, Path(folder) / "store.json")
