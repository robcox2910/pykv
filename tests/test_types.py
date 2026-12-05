"""Tests for value type handling and serialisation."""

import pytest

from pykv.errors import SerializationError
from pykv.types import (
    StorableValue,
    check_storable,
    deserialize_value,
    serialize_value,
    storable_copy,
)

EXPECTED_INT = 42
EXPECTED_FLOAT = 3.14
# Far deeper than Python's recursion limit (1000 by default).
TOO_DEEP = 100_000


class TestSerializeValue:
    """Test serialising Python values to storable format."""

    def test_serialize_string(self) -> None:
        """Serialise a string value."""
        result = serialize_value("hello")
        assert result == {"type": "str", "data": "hello"}

    def test_serialize_int(self) -> None:
        """Serialise an integer value."""
        result = serialize_value(42)
        assert result == {"type": "int", "data": 42}

    def test_serialize_float(self) -> None:
        """Serialise a float value."""
        result = serialize_value(3.14)
        assert result == {"type": "float", "data": 3.14}

    def test_serialize_bool(self) -> None:
        """Serialise a boolean value."""
        result = serialize_value(True)
        assert result == {"type": "bool", "data": True}

    def test_serialize_none(self) -> None:
        """Serialise None."""
        result = serialize_value(None)
        assert result == {"type": "NoneType", "data": None}

    def test_serialize_list(self) -> None:
        """Serialise a list value."""
        result = serialize_value([1, 2, 3])
        assert result == {"type": "list", "data": [1, 2, 3]}

    def test_serialize_dict(self) -> None:
        """Serialise a dict value."""
        result = serialize_value({"a": 1})
        assert result == {"type": "dict", "data": {"a": 1}}

    def test_serialize_unsupported_type_raises(self) -> None:
        """Raise SerializationError for unsupported types."""
        with pytest.raises(SerializationError, match="Cannot store"):
            serialize_value(object())  # type: ignore[arg-type]

    def test_top_level_tuple_raises(self) -> None:
        """Reject a tuple stored directly (top-level guard)."""
        with pytest.raises(SerializationError, match="Cannot store"):
            serialize_value((1, 2))  # type: ignore[arg-type]

    def test_nested_tuple_raises(self) -> None:
        """Reject a tuple tucked inside a list, rather than quietly turning it into a list."""
        with pytest.raises(SerializationError, match=r"'tuple' at \[0\]"):
            serialize_value([(1, 2), (3, 4)])

    def test_nested_non_string_keys_raise(self) -> None:
        """Reject a dict key that isn't text, rather than quietly turning it into text."""
        with pytest.raises(SerializationError, match="key 1"):
            serialize_value({1: "a", 2: "b"})  # type: ignore[dict-item]

    def test_nested_set_raises(self) -> None:
        """Reject a set nested deep inside dicts and lists, naming where it is."""
        with pytest.raises(SerializationError, match=r"'set' at \['team'\]\[1\]"):
            serialize_value({"team": ["Alice", {"Bob"}]})


class TestCheckStorable:
    """Test the check that set() uses to refuse values that could never be saved."""

    @pytest.mark.parametrize(
        "value",
        ["hi", 42, 3.14, float("inf"), True, None, [1, [2, {"a": None}]], {"a": {"b": [1.5]}}],
    )
    def test_accepts_saveable_values(self, value: StorableValue) -> None:
        """Accept every supported type, however deeply lists and dicts are nested."""
        check_storable(value)

    @pytest.mark.parametrize(
        "value",
        [(1, 2), {1, 2}, frozenset([1]), b"bytes", object(), [1, (2, 3)], {"a": {1: "x"}}],
    )
    def test_rejects_unsaveable_values(self, value: object) -> None:
        """Reject tuples, sets, bytes, objects and non-text keys, at any depth."""
        with pytest.raises(SerializationError, match="Cannot store"):
            check_storable(value)  # type: ignore[arg-type]

    def test_rejects_a_list_that_contains_itself(self) -> None:
        """Reject a list that holds itself, which JSON could never write out."""
        loop: list[object] = []
        loop.append(loop)
        with pytest.raises(SerializationError, match="contains itself"):
            check_storable(loop)

    def test_rejects_a_value_nested_too_deeply(self) -> None:
        """Reject lists nested so deep that Python runs out of room to check them."""
        deep: list[object] = []
        for _ in range(TOO_DEEP):
            deep = [deep]
        with pytest.raises(SerializationError, match="nested this deeply"):
            check_storable(deep)

    def test_accepts_the_same_list_twice(self) -> None:
        """Accept one list used in two places: that's sharing, not a loop."""
        shared = [1, 2]
        check_storable([shared, shared])


class TestDeserializeValue:
    """Test deserialising stored format back to Python values."""

    def test_deserialize_string(self) -> None:
        """Deserialise a string record."""
        result = deserialize_value({"type": "str", "data": "hello"})
        assert result == "hello"

    def test_deserialize_int(self) -> None:
        """Deserialise an integer record."""
        result = deserialize_value({"type": "int", "data": EXPECTED_INT})
        assert result == EXPECTED_INT

    def test_deserialize_float(self) -> None:
        """Deserialise a float record."""
        result = deserialize_value({"type": "float", "data": EXPECTED_FLOAT})
        assert result == EXPECTED_FLOAT

    def test_deserialize_bool(self) -> None:
        """Deserialise a boolean record."""
        result = deserialize_value({"type": "bool", "data": True})
        assert result is True

    def test_deserialize_none(self) -> None:
        """Deserialise a None record."""
        result = deserialize_value({"type": "NoneType", "data": None})
        assert result is None

    def test_deserialize_list(self) -> None:
        """Deserialise a list record."""
        result = deserialize_value({"type": "list", "data": [1, 2]})
        assert result == [1, 2]

    def test_deserialize_dict(self) -> None:
        """Deserialise a dict record."""
        result = deserialize_value({"type": "dict", "data": {"a": 1}})
        assert result == {"a": 1}

    def test_missing_type_key_raises(self) -> None:
        """Raise SerializationError when 'type' key is missing."""
        with pytest.raises(SerializationError, match="must contain"):
            deserialize_value({"data": "hello"})

    def test_missing_data_key_raises(self) -> None:
        """Raise SerializationError when 'data' key is missing."""
        with pytest.raises(SerializationError, match="must contain"):
            deserialize_value({"type": "str"})

    def test_unknown_type_raises(self) -> None:
        """Raise SerializationError for unknown type names."""
        with pytest.raises(SerializationError, match="Unknown type"):
            deserialize_value({"type": "set", "data": [1, 2]})

    def test_type_mismatch_raises(self) -> None:
        """Raise SerializationError when data does not match the declared type."""
        with pytest.raises(SerializationError, match="Expected data of type"):
            deserialize_value({"type": "int", "data": "not_a_number"})

    def test_non_string_type_raises(self) -> None:
        """Raise SerializationError when type is not a string."""
        with pytest.raises(SerializationError, match="Expected 'type' to be a string"):
            deserialize_value({"type": 123, "data": "hello"})


class TestRoundTrip:
    """Test serialising and then deserialising preserves the value."""

    @pytest.mark.parametrize(
        "value",
        [
            "hello",
            42,
            3.14,
            True,
            False,
            None,
            [1, "two", 3.0],
            {"nested": {"deep": True}},
        ],
        ids=["str", "int", "float", "true", "false", "none", "list", "dict"],
    )
    def test_round_trip(self, value: object) -> None:
        """Serialise and deserialise a value, expecting the same result."""
        record = serialize_value(value)  # type: ignore[arg-type]
        result = deserialize_value(record)
        assert result == value


class TestStorableCopy:
    """Test storable_copy, which checks a value and copies it in one pass."""

    def test_copy_is_equal_but_shares_nothing(self) -> None:
        """Return an equal value whose lists and dicts are all new."""
        inner = [1, 2]
        value: StorableValue = {"a": inner, "b": {"c": None}}
        copied = storable_copy(value)
        assert copied == value
        assert copied is not value
        assert isinstance(copied, dict)
        assert copied["a"] is not inner

    def test_the_same_list_twice_becomes_two_copies(self) -> None:
        """Copy a list used in two places into two separate lists."""
        shared = [1]
        copied = storable_copy([shared, shared])
        assert copied == [[1], [1]]
        assert isinstance(copied, list)
        assert copied[0] is not copied[1]

    @pytest.mark.parametrize("value", [(1, 2), [1, {2}], {"a": {1: "x"}}])
    def test_refuses_what_check_storable_refuses(self, value: object) -> None:
        """Raise the same SerializationError check_storable would."""
        with pytest.raises(SerializationError, match="Cannot store"):
            storable_copy(value)  # type: ignore[arg-type]

    def test_refuses_a_list_that_contains_itself(self) -> None:
        """Refuse a loop instead of copying forever."""
        loop: list[object] = []
        loop.append(loop)
        with pytest.raises(SerializationError, match="contains itself"):
            storable_copy(loop)

    def test_refuses_a_value_nested_too_deeply(self) -> None:
        """Refuse lists nested deeper than Python can follow."""
        deep: list[object] = []
        for _ in range(TOO_DEEP):
            deep = [deep]
        with pytest.raises(SerializationError, match="nested this deeply"):
            storable_copy(deep)
