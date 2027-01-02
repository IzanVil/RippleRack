"""The list of values that a field may declare: what it accepts and what a change of it means."""

from __future__ import annotations

from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ripplerack.models import SchemaField
from ripplerack.parser import ErrorCode, RippleRackError, load_schema
from ripplerack.semver import ChangeKind, ChangeLevel, SchemaChange, diff_schemas
from tests.helpers import make_schema

TEXTS = st.lists(st.text(), min_size=1, max_size=20, unique=True)
NUMBERS = st.lists(st.integers(), min_size=1, max_size=20, unique=True)


def loaded_field(tmp_path: Path, declaration: str) -> SchemaField:
    path = tmp_path / "schema.yaml"
    path.write_text(f"name: orders\nversion: 1.0.0\nfields:\n  - {declaration}\n")
    [field] = load_schema(path).fields
    return field


def changes(old: list[object] | None, new: list[object] | None) -> list[SchemaChange]:
    kind = (
        "integer" if any(isinstance(value, int) for value in [*(old or []), *(new or [])]) else ""
    )
    before, after = (
        make_schema("1.0.0", {"name": "status", "type": kind or "string", "values": values})
        for values in (old, new)
    )
    return diff_schemas(before, after).changes


def only_change(old: list[object] | None, new: list[object] | None) -> SchemaChange:
    [change] = changes(old, new)
    assert change.kind is ChangeKind.VALUES_CHANGED
    assert change.field == "status"
    return change


def test_a_field_lists_no_values_unless_it_says_so(tmp_path: Path) -> None:
    assert loaded_field(tmp_path, "{name: status, type: string}").values is None


@pytest.mark.parametrize(
    ("declaration", "values"),
    [
        ("{name: status, type: string, values: [pending, paid]}", ["pending", "paid"]),
        ("{name: status, type: string, values: ['no', '1', '']}", ["no", "1", ""]),
        ("{name: priority, type: integer, values: [3, 1, 2]}", [3, 1, 2]),
    ],
)
def test_text_and_integer_fields_keep_their_values_in_order(
    tmp_path: Path, declaration: str, values: list[object]
) -> None:
    assert loaded_field(tmp_path, declaration).values == values


@pytest.mark.parametrize(
    ("declaration", "message"),
    [
        (
            "{name: open, type: string, values: [yes, no]}",
            "True is not text or a whole number: write it in quotes if it is text",
        ),
        (
            "{name: day, type: string, values: [2024-01-01]}",
            "datetime.date(2024, 1, 1) is not text or a whole number",
        ),
        ("{name: status, type: string, values: [paid, null]}", "None is not text"),
        ("{name: ratio, type: string, values: [1.5]}", "1.5 is not text or a whole number"),
        (
            "{name: status, type: string, values: [a, 1]}",
            "field 'status' is of type string, but 1 is not",
        ),
        (
            "{name: size, type: integer, values: ['1']}",
            "field 'size' is of type integer, but '1' is not",
        ),
        ("{name: status, type: string, values: []}", "field 'status' lists no values"),
        (
            "{name: status, type: string, values: [a, b, a]}",
            "field 'status' lists the same value twice: 'a'",
        ),
        (
            "{name: ratio, type: float, values: [1, 2]}",
            "field 'ratio' is of type float: only string and integer fields list their values",
        ),
        ("{name: status, type: string, values: paid}", "Input should be a valid list"),
    ],
)
def test_a_list_that_makes_no_sense_is_refused(
    tmp_path: Path, declaration: str, message: str
) -> None:
    with pytest.raises(RippleRackError) as excinfo:
        loaded_field(tmp_path, declaration)
    assert excinfo.value.code is ErrorCode.VALIDATION_FAILED
    assert message in str(excinfo.value)


@pytest.mark.parametrize(
    ("old", "new", "level", "breaks_readers", "message"),
    [
        (
            ["pending", "paid"],
            ["pending", "paid", "refunded"],
            ChangeLevel.MAJOR,
            True,
            "field 'status' may now be 'refunded'",
        ),
        (
            ["pending", "paid"],
            None,
            ChangeLevel.MAJOR,
            True,
            "field 'status' now accepts any string",
        ),
        ([1, 2], None, ChangeLevel.MAJOR, True, "field 'status' now accepts any integer"),
        (
            ["pending", "paid", "cancelled"],
            ["pending", "paid"],
            ChangeLevel.MINOR,
            False,
            "field 'status' is no longer 'cancelled'",
        ),
        (
            None,
            ["pending", "paid"],
            ChangeLevel.MINOR,
            False,
            "field 'status' only accepts 'pending', 'paid'",
        ),
        (
            ["pending", "paid"],
            ["paid", "pending"],
            ChangeLevel.PATCH,
            False,
            "field 'status' values reordered",
        ),
        (
            ["pending", "paid"],
            ["pending", "settled"],
            ChangeLevel.MAJOR,
            True,
            "field 'status' may now be 'settled', is no longer 'paid'",
        ),
        ([1, 2], [1, 2, 3], ChangeLevel.MAJOR, True, "field 'status' may now be 3"),
    ],
)
def test_each_change_of_the_values_has_its_level(
    old: list[object] | None,
    new: list[object] | None,
    level: ChangeLevel,
    breaks_readers: bool,
    message: str,
) -> None:
    change = only_change(old, new)
    assert (change.level, change.breaks_readers) == (level, breaks_readers)
    assert change.message == message


def test_the_same_values_are_no_change() -> None:
    assert changes(["a", "b"], ["a", "b"]) == []


def test_a_change_of_type_is_told_without_the_values_that_change_with_it() -> None:
    old = make_schema("1.0.0", {"name": "status", "values": ["1", "2"]})
    new = make_schema("2.0.0", {"name": "status", "type": "integer", "values": [1, 2, 3]})
    assert [change.kind for change in diff_schemas(old, new).changes] == [ChangeKind.TYPE_CHANGED]


def test_every_value_of_a_long_list_is_compared_but_the_message_lists_ten() -> None:
    old: list[object] = [f"v{number}" for number in range(40)]
    new: list[object] = [*old[:39], "v99"]
    assert only_change(old, new).message == "field 'status' may now be 'v99', is no longer 'v39'"
    assert only_change(None, old).message.endswith("'v9', … (40 in all)")


def test_a_message_stays_on_one_line_and_sends_nothing_to_the_terminal() -> None:
    message = only_change(["a"], ["a", "\x1b[31mred\nline"]).message
    assert message == r"field 'status' may now be '\x1b[31mred\nline'"


@given(st.one_of(TEXTS, NUMBERS), st.data())
def test_only_a_value_that_was_not_there_breaks_readers(
    values: list[object], data: st.DataObject
) -> None:
    some = data.draw(st.lists(st.sampled_from(values), min_size=1, unique=True))
    narrowed = changes(values, some)
    widened = changes(some, values)
    assert not any(change.breaks_readers for change in narrowed)
    assert any(change.breaks_readers for change in widened) is (set(some) != set(values))
