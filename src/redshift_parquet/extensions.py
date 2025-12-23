"""Extension type registration for psycopg2 and psycopg3."""


def register_types(cursor):
    """
    Register custom Redshift types on a psycopg connection.

    Automatically detects whether you're using psycopg2 or psycopg3.
    """
    module_name = type(cursor).__module__

    if module_name.startswith("psycopg2"):
        try:
            from . import _psycopg2
        except ImportError:
            raise ImportError(
                "psycopg2 is required. Install with: pip install redshift-parquet[psycopg2]"
            )
        return _psycopg2.register_types(cursor)

    elif module_name.startswith("psycopg"):
        try:
            from . import _psycopg3
        except ImportError:
            raise ImportError(
                "psycopg is required. Install with: pip install redshift-parquet[psycopg]"
            )
        return _psycopg3.register_types(cursor)

    else:
        raise TypeError(
            f"Unsupported connection type: {type(cursor)}. "
            "Expected psycopg2 or psycopg3 connection."
        )
