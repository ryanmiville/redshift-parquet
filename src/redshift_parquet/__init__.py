"""Redshift Parquet library."""

__version__ = "0.1.0"


def redshift_columns(engine, table) -> list[str]:
    """returns the columns of the redshift table in order"""
    ...


def write_table_to_parquet(pg_engine, redshift_engine, table, parquet_file) -> None:
    """write the postgres table as redshift copy-compatible parquet"""
    ...
