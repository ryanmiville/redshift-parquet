import polars as pl
import pytest

import redshift_parquet.truncate_columns as tc


@pytest.mark.parametrize(
    "input_str,max_bytes,expected",
    [
        # No truncation needed
        ("hello", 10, "hello"),
        ("short", 100, "short"),
        # Simple ASCII truncation
        ("hello world", 5, "hello"),
        ("abcdefgh", 4, "abcd"),
        # Multi-byte characters - emojis (4 bytes each)
        ("🎉🎉🎉", 8, "🎉🎉"),
        ("🎉🎉🎉", 7, "🎉"),  # Incomplete emoji should be dropped
        # Multi-byte characters - accented (é is 2 bytes)
        ("Café", 5, "Café"),
        ("Café", 4, "Caf"),  # Cut off the é
        # Multi-byte characters - CJK (3 bytes each)
        ("世界你好", 6, "世界"),
        ("世界你好", 7, "世界"),  # Incomplete character dropped
        # Edge cases
        (None, 10, None),
        ("", 10, ""),
        ("test", 0, ""),
    ],
)
def test_str_columns(input_str: str | None, max_bytes: int, expected: str | None):
    df = pl.DataFrame({"text": [input_str]})
    result = tc.str_columns(df, max_bytes=max_bytes)
    assert result["text"][0] == expected


@pytest.mark.parametrize(
    "input_str,max_bytes,expected",
    [
        # No truncation needed
        ('{"a":"hello"}', 100, '{"a":"hello"}'),
        # Simple ASCII truncation
        ('{"a":"abcdefghijklmn"}', 11, '{"a":null}'),
        # Multi-byte characters - emojis (4 bytes each)
        ('{"a":"🎉🎉🎉🎉"}', 11, '{"a":null}'),
        # Multiple fields
        ('{"a":"abcdefghijklmnopqrstuvwxyz","b":"abc"}', 21, '{"a":null,"b":"abc"}'),
        # Lists
        ('{"a":["a","abcdefghijklmnopqrstuvwxyz","abc"]}', 25, '{"a":["a",null,"abc"]}'),
        ('["a","abcdefghijklmnopqrstuvwxyz","abc"]', 25, '["a",null,"abc"]'),
        # Edge cases
        (None, 10, None),
        ('["abc","def","ghi"]', 8, None),
        ('{"a":""}', 8, '{"a":""}'),
        ('{"a":""}', 5, None),
        ('{"a":"test"}', 0, None),
    ],
)
def test_json_columns(input_str: str | None, max_bytes: int, expected: str | None):
    df = pl.DataFrame({"json_obj": [input_str]})
    result = tc.str_columns(df, max_bytes=max_bytes)
    assert result["json_obj"][0] == expected


@pytest.mark.parametrize(
    "input_list,max_str_bytes,max_super_bytes,expected",
    [
        # No truncation needed
        (["short"], 100, 100, ["short"]),
        # Simple ASCII truncation
        (["hello world", "", "world"], 5, 7, ["hello", ""]),
        (["abcdefgh"], 4, 4, ["abcd"]),
        # Multi-byte characters - emojis (4 bytes each)
        (["🎉🎉🎉"], 8, 8, ["🎉🎉"]),
        (["🎉", "🎉"], 5, 7, ["🎉"]),  # Incomplete emoji should be dropped
        # Multi-byte characters - accented (é is 2 bytes)
        (["Café"], 5, 10, ["Café"]),
        (["Café"], 4, 10, ["Caf"]),  # Cut off the é
        # Multi-byte characters - CJK (3 bytes each)
        (["世","界", "你好"], 5, 20, ["世", "界", "你"]),  # Incomplete character dropped
        # Multiple items

        # Edge cases
        (None, 10, 10, None),
        ([""], 10, 10, [""]),
        (["test"], 0, 0, [""]),
        ([None, "test", "case"], 5, 5, [None, "test"]),
    ],
)
def test_list_columns(input_list: list[str] | None, max_str_bytes: int, max_super_bytes: int, expected: list[str] | None):
    df = pl.DataFrame({"list_col": [input_list]})
    result = tc.list_columns(df, max_str_bytes=max_str_bytes, max_super_bytes=max_super_bytes)
    if input_list is not None:
        assert result["list_col"][0].to_list() == expected


def test_truncate_columns():
    df = pl.DataFrame({
        "str_col": ["abcdefghijklm"],
        "json_col": ['{"a":"1234567890"}'],
        "list_col": [["abcdefghijklm", "nopqrstuvwxyz"]],
    })
    result = tc.truncate_columns(df, max_str_bytes=10, max_super_bytes=15)
    assert result["str_col"][0] == "abcdefghij"
    assert result["json_col"][0] == '{"a":null}'
    assert result["list_col"][0].to_list() == ["abcdefghij"]
