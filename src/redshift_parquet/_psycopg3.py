"""psycopg (v3) extension type registration."""

from typing import Final

from psycopg import Cursor
from psycopg.abc import Buffer
from psycopg.adapt import Loader


_UUID_OID: Final = 2950
_JSON_OID: Final = 114
_JSONB_OID: Final = 3802


class UUIDToStrLoader(Loader):
    """Loader that converts UUID values to strings."""
    def load(self, data: Buffer) -> str:
        if isinstance(data, memoryview):
            data = bytes(data)
        return data.decode("utf-8", errors="strict")

class JSONToStrLoader(Loader):
    """Loader that converts JSON/JSONB values to strings."""
    def load(self, data: Buffer) -> str:
        if isinstance(data, memoryview):
            data = bytes(data)
        return data.decode("utf-8", errors="strict")


def register_types(cursor: Cursor) -> None:
    """Register custom types for psycopg v3."""
    adapters = cursor.adapters

    adapters.register_loader(_UUID_OID, UUIDToStrLoader)

    adapters.register_loader(_JSON_OID, JSONToStrLoader)

    adapters.register_loader(_JSONB_OID, JSONToStrLoader)
