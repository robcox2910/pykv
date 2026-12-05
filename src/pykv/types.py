"""Value type handling and serialization for PyKV.

Imagine you have a backpack where you can store different things: books
(strings), calculators (numbers), lists (shopping lists), and folders
(dictionaries). This module makes sure every item is properly wrapped
before storing and properly unwrapped when you take it out.

Supported types: str, int, float, list, dict, bool, and None. Lists and
dicts can hold each other, as deep as you like, as long as everything inside
is one of those types and every dict key is a string.
"""

import json
from typing import cast

from pykv.errors import SerializationError

# The types that PyKV can store -- like the items allowed in your backpack.
StorableValue = str | int | float | list[object] | dict[str, object] | bool | None

# Map from type name string to actual Python type for deserialization.
_TYPE_NAME_MAP: dict[str, type[object]] = {
    "str": str,
    "int": int,
    "float": float,
    "list": list,
    "dict": dict,
    "bool": bool,
    "NoneType": type(None),
}

# The types allowed at the bottom of a nested value (the leaves of the tree).
_PLAIN_TYPES: tuple[type[object], ...] = (str, int, float, bool, type(None))


def _where(path: str) -> str:
    """Describe where a bad piece sits, like " at ['team'][1]", or nothing for the top."""
    return f" at {path}" if path else ""


def _cannot_store(reason: str) -> SerializationError:
    """Build the error that explains why a value can't be stored."""
    supported = ", ".join(_TYPE_NAME_MAP)
    return SerializationError(f"Cannot store {reason}. Supported types: {supported}")


def _check_piece(value: object, path: str, open_containers: set[int]) -> None:
    """Check one piece of a value, then every piece inside it.

    Args:
        value: The piece to check.
        path: Where the piece sits inside the whole value, like ``['team'][1]``.
        open_containers: The ids of the lists and dicts we are inside right now,
            so a list that contains itself is caught instead of looping forever.

    Raises:
        SerializationError: If the piece, or anything inside it, can't be saved.

    """
    if type(value) in _PLAIN_TYPES:
        return
    if type(value) not in (list, dict):
        reason = f"a value of type {type(value).__name__!r}{_where(path)}"
        raise _cannot_store(reason)
    container_id = id(value)
    if container_id in open_containers:
        reason = f"a value that contains itself{_where(path)}"
        raise _cannot_store(reason)
    open_containers.add(container_id)
    if isinstance(value, list):
        for index, item in enumerate(cast("list[object]", value)):
            _check_piece(item, f"{path}[{index}]", open_containers)
    else:
        for key, item in cast("dict[object, object]", value).items():
            if not isinstance(key, str):
                reason = f"a dict with key {key!r}{_where(path)}: keys must be strings"
                raise _cannot_store(reason)
            _check_piece(item, f"{path}[{key!r}]", open_containers)
    open_containers.discard(container_id)


def check_storable(value: StorableValue) -> None:
    """Make sure a value can be saved to disk and loaded back exactly the same.

    Like a guard at the backpack zip who checks every item before it goes in.
    JSON has no tuples or sets and only allows string keys, so a tuple tucked
    inside a list would come back as a list. Checking here means the mistake is
    reported by ``set``, where you made it, instead of much later by
    ``save_store``.

    Args:
        value: The value to check, including everything nested inside it.

    Raises:
        SerializationError: If the value, or anything inside it, is not a
            supported type, or a dict key is not a string. The message says
            where the bad piece is, like ``at ['team'][1]``.

    """
    try:
        _check_piece(value, "", set())
    except RecursionError as exc:
        msg = "Cannot store a value nested this deeply"
        raise SerializationError(msg) from exc


def serialize_value(value: StorableValue) -> dict[str, object]:
    """Convert a Python value into a dictionary that can be saved as JSON.

    Think of this like putting a label on a box before storing it.
    The label says what type of item is inside (string, number, list, etc.)
    so you know how to unpack it later.

    Args:
        value: The value to serialize. Must be a supported type.

    Returns:
        A dictionary with "type" and "data" keys.

    Raises:
        SerializationError: If the value, or anything inside it, is not a
            supported type (see ``check_storable``).

    """
    check_storable(value)
    # Round-trip through JSON so the saved copy shares nothing with the original.
    data = json.loads(json.dumps(value))
    return {"type": type(value).__name__, "data": data}


def deserialize_value(record: dict[str, object]) -> StorableValue:
    """Convert a serialized dictionary back into a Python value.

    This is like reading the label on a box and unpacking the item
    inside so you can use it again.

    Args:
        record: A dictionary with "type" and "data" keys.

    Returns:
        The original Python value.

    Raises:
        SerializationError: If the record is malformed or the type is unknown.

    """
    if "type" not in record or "data" not in record:
        msg = "Record must contain 'type' and 'data' keys"
        raise SerializationError(msg)

    type_name = record["type"]
    if not isinstance(type_name, str):
        msg = f"Expected 'type' to be a string, got {type(type_name).__name__}"
        raise SerializationError(msg)

    if type_name not in _TYPE_NAME_MAP:
        msg = f"Unknown type {type_name!r}. Supported types: {', '.join(_TYPE_NAME_MAP)}"
        raise SerializationError(msg)

    data = record["data"]

    # For None, just return None regardless of what data says.
    if type_name == "NoneType":
        return None

    expected_type = _TYPE_NAME_MAP[type_name]
    if not isinstance(data, expected_type):
        msg = f"Expected data of type {type_name}, got {type(data).__name__}"
        raise SerializationError(msg)

    return data  # type: ignore[return-value]
