"""psycopg2 extension type registration."""

from typing import Final
import psycopg2
from psycopg2.extensions import register_adapter, register_type
from psycopg2.extensions import cursor



def _cast_uuid_to_str(uuid_value: str | bytes | None, _cur: cursor) -> str | None:
    if isinstance(uuid_value, bytes):
        return uuid_value.decode("utf-8", errors="strict")
    return str(uuid_value) if uuid_value is not None else None


def _cast_json_to_str(json_value: str | bytes | None, _cur: cursor) -> str | None:
    if isinstance(json_value, bytes):
        return json_value.decode("utf-8", errors="ignore")
    return json_value


_UUID_OID: Final = 2950
_JSON_OID: Final = 114
_JSONB_OID: Final = 3802

UUID_TO_STR: Final = psycopg2.extensions.new_type(
    (_UUID_OID,), "UUID_TO_STR", _cast_uuid_to_str
)

JSON_TO_STR: Final = psycopg2.extensions.new_type(
    (_JSON_OID, _JSONB_OID), "JSON_TO_STR", _cast_json_to_str
)

def register_types(cur: cursor):
    """Register custom types for psycopg2."""
    psycopg2.extensions.register_type(UUID_TO_STR, cur)
    psycopg2.extensions.register_type(JSON_TO_STR, cur)
