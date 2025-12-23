import json
from typing import Any, overload
import polars as pl
import polars.selectors as cs

# The maximum bytes allowed for a Redshift string column
DEFAULT_STR_MAX_BYTES = 65_535
# The maximum bytes allowed for a Redshift super column
DEFAULT_SUPER_MAX_BYTES = 16_384_000


def truncate_columns(
    df: pl.DataFrame,
    max_str_bytes: int = DEFAULT_STR_MAX_BYTES,
    max_super_bytes: int = DEFAULT_SUPER_MAX_BYTES,
) -> pl.DataFrame:
    """
    Truncate all string and list[str] columns using `max_bytes`.

    - String columns: truncated to `max_bytes`
    - List columns: elements included until cumulative size reaches `max_bytes`
    - JSON object strings: fields truncated to `max_bytes`
    - JSON array strings: elements truncated to `max_bytes`
    """

    df = str_columns(df, max_str_bytes)
    return list_columns(df, max_str_bytes, max_super_bytes)


def str_columns(
    df: pl.DataFrame,
    max_bytes: int = DEFAULT_STR_MAX_BYTES,
) -> pl.DataFrame:
    """
    Truncate string columns to `max_bytes`.
    If the column holds a valid JSON object, the fields of that object will be truncated.
    If the column holds a valid JSON array, the elements of that array will be truncated.
    """

    def truncate_fn(x: str) -> str | None:
        try:
            obj = json.loads(x)
            return _truncate_json_fields(obj, max_bytes)
        except json.JSONDecodeError:
            return _truncate_bytes(x, max_bytes)

    columns = df.select(cs.string()).columns

    return df.with_columns(
        [
            pl.when(pl.col(col).str.len_bytes() > max_bytes)
            .then(pl.col(col).map_elements(truncate_fn, return_dtype=pl.Utf8))
            .otherwise(pl.col(col))
            .alias(col)
            for col in columns
        ]
    )


def list_columns(
    df: pl.DataFrame,
    max_str_bytes: int = DEFAULT_STR_MAX_BYTES,
    max_super_bytes: int = DEFAULT_SUPER_MAX_BYTES,
) -> pl.DataFrame:
    """Include list elements until their cumulative byte size reaches `max_bytes`."""

    def list_bytes(col: str) -> pl.Expr:
        return pl.col(col).list.eval(pl.element().str.len_bytes()).list.sum()

    def truncate_fn(values: list[str | None]) -> list[str | None]:
        results: list[str | None] = []
        acc = 0

        for v in values:
            v = _truncate_bytes(v, max_str_bytes) if v else v
            num_bytes = len(v.encode("utf-8")) if v else 0
            if num_bytes + acc > max_super_bytes:
                return results
            results.append(v)
            acc += num_bytes

        return results

    columns = df.select(cs.list(cs.string())).columns

    return df.with_columns(
        [
            pl.when(list_bytes(col) > max_str_bytes)
            .then(pl.col(col).map_elements(truncate_fn, return_dtype=pl.List(pl.Utf8)))
            .otherwise(pl.col(col))
            .alias(col)
            for col in columns
        ]
    )


def _truncate_json_fields(json_obj: Any, max_bytes: int) -> str | None:
    def truncate(value: Any) -> Any:
        match value:
            case str():
                return _nullify_bytes(value, max_bytes)
            case list():
                trunc = [truncate(item) for item in value]
                return _nullify_bytes(trunc, max_bytes)
            case dict():
                return {k: truncate(v) for k, v in value.items()}
            case _:
                return value

    truncated = truncate(json_obj)
    if truncated is None:
        return None
    json_str = _min_json(truncated)

    encoded = json_str.encode("utf-8")
    new_size = len(encoded)
    if new_size > max_bytes:
        return None

    return json_str


def _truncate_bytes(s: str, max_bytes: int) -> str:
    encoded = s.encode("utf-8")
    if len(encoded) <= max_bytes:
        return s
    # Truncate and decode, ignoring errors for incomplete multi-byte sequences
    return encoded[:max_bytes].decode("utf-8", errors="ignore")


@overload
def _nullify_bytes(value: str, max_bytes: int) -> str | None: ...


@overload
def _nullify_bytes(value: list[str], max_bytes: int) -> list[str] | None: ...


def _nullify_bytes(value: str | list[Any], max_bytes: int) -> str | list[Any] | None:
    s = value if isinstance(value, str) else _min_json(value)

    encoded = s.encode("utf-8")
    if len(encoded) >= max_bytes:
        return None
    return value

def _min_json(obj: Any) -> str:
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)
