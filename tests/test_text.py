from __future__ import annotations

import pytest

from ripplerack.text import listing


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        (0, ""),
        (1, "'n0'"),
        (10, ", ".join(f"'n{i}'" for i in range(10))),
        (11, ", ".join(f"'n{i}'" for i in range(10)) + ", … (11 in all)"),
    ],
)
def test_a_list_of_names_is_cut_after_ten_with_a_count(count: int, expected: str) -> None:
    assert listing([f"n{i}" for i in range(count)]) == expected
