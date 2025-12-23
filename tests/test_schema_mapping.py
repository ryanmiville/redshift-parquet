from typing import final
import enum
import pytest
import polars as pl
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    Float,
    Integer,
    Interval,
    LargeBinary,
    Numeric,
    SmallInteger,
    String,
    Text,
    Time,
)
from sqlalchemy.dialects.postgresql import (
    ARRAY,
    BIGINT,
    BOOLEAN,
    BYTEA,
    CHAR,
    DOUBLE_PRECISION,
    INTEGER,
    JSON,
    JSONB,
    MONEY,
    REAL,
    SMALLINT,
    TEXT,
    TIMESTAMP,
    UUID,
    VARCHAR,
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.types import TypeEngine

from redshift_parquet.schema_mapping import (
    ColumnType,
    SchemaMapping
)

Base = declarative_base()


class Status(enum.Enum):
    """Example enum for testing"""

    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@final
class Model(Base):
    __tablename__ = "model"

    id = Column(Integer, primary_key=True)

    # numeric types
    bigint_col = Column(BIGINT, primary_key=True)
    int_col = Column(INTEGER)
    smallint_col = Column(SMALLINT)
    real_col = Column(REAL)
    double_col = Column(DOUBLE_PRECISION)
    numeric_col = Column(Numeric(15, 4))
    float_col = Column(Float)
    money_col = Column(MONEY)

    # string types
    char_col = Column(CHAR(10))
    varchar_col = Column(VARCHAR(255))
    text_col = Column(TEXT)
    uuid_col = Column(UUID)

    # date/time types
    date_col = Column(Date)
    time_col = Column(Time)
    timestamp_col = Column(TIMESTAMP)
    timestamp_tz_col = Column(TIMESTAMP(timezone=True))
    interval_col = Column(Interval)

    # special types
    bool_col = Column(BOOLEAN)
    binary_col = Column(BYTEA)
    json_col = Column(JSON)
    jsonb_col = Column(JSONB)

    # array types
    int_array = Column(ARRAY(Integer))
    text_array = Column(ARRAY(Text))
    float_array = Column(ARRAY(Float))

    # enum types
    status = Column(Enum(Status))




def assert_column_type(actual: ColumnType, expected: ColumnType):
    assert actual == expected, (
        f"expected {expected!r}, got {actual!r}"
    )


@pytest.mark.parametrize(
    "column_type,expected_pg_type,expected_polars_type",
    [
        # Integer types
        (BigInteger(), "bigint", pl.Int64),
        (Integer(), "integer", pl.Int32),
        (SmallInteger(), "smallint", pl.Int16),
        (BIGINT(), "bigint", pl.Int64),
        (INTEGER(), "integer", pl.Int32),
        (SMALLINT(), "smallint", pl.Int16),
        # Floating point types
        (Float(), "float", pl.Float64),
        (REAL(), "real", pl.Float32),
        (DOUBLE_PRECISION(), "double precision", pl.Float64),
        (MONEY(), "money", pl.Float64),
        # String types
        (String(100), "varchar(100)", pl.Utf8),
        (Text(), "text", pl.Utf8),
        (CHAR(10), "char(10)", pl.Utf8),
        (VARCHAR(255), "varchar(255)", pl.Utf8),
        (TEXT(), "text", pl.Utf8),
        # Binary type
        (LargeBinary(), "bytea", pl.Binary),
        (BYTEA(), "bytea", pl.Binary),
        # Boolean
        (Boolean(), "boolean", pl.Boolean),
        (BOOLEAN(), "boolean", pl.Boolean),
        # UUID
        (UUID(), "uuid", pl.Utf8),
        # JSON types
        (JSON(), "json", pl.Utf8),
        (JSONB(), "jsonb", pl.Utf8),
        # Date/Time types
        (Date(), "date", pl.Date),
        (Time(), "time without time zone", pl.Time),
        (DateTime(), "timestamp without time zone", pl.Datetime),
        (TIMESTAMP(), "timestamp without time zone", pl.Datetime),
        (TIMESTAMP(timezone=True), "timestamp with time zone", pl.Datetime),
        (Interval(), "interval", pl.Duration),
        # Array types
        (ARRAY(Integer), "integer[]", pl.List(pl.Int32)),
        (ARRAY(String), "varchar[]", pl.List(pl.Utf8)),
        # Enum types
        (Enum(Status), "status", pl.Utf8),
    ],
)
def test_column_type_mapping(column_type: type[TypeEngine], expected_pg_type: str, expected_polars_type: pl.DataType):
    column = Column("test_col", column_type)
    actual = ColumnType.from_column(column)

    expected = ColumnType(expected_pg_type, expected_polars_type)
    assert_column_type(actual, expected)


def test_sqlalchemy_to_polars():
    schema = SchemaMapping(Model)  # pyright: ignore[reportArgumentType]

    assert_column_type(schema["id"], ColumnType("integer", pl.Int32))

    # Numeric types
    assert_column_type(schema["bigint_col"], ColumnType("bigint", pl.Int64))
    assert_column_type(schema["int_col"], ColumnType("integer", pl.Int32))
    assert_column_type(schema["smallint_col"], ColumnType("smallint", pl.Int16))
    assert_column_type(schema["real_col"], ColumnType("real", pl.Float32))
    assert_column_type(schema["double_col"], ColumnType("double precision", pl.Float64))
    assert_column_type(schema["numeric_col"], ColumnType("numeric(15, 4)", pl.Float64))
    assert_column_type(schema["float_col"], ColumnType("float", pl.Float64))
    assert_column_type(schema["money_col"], ColumnType("money", pl.Float64))

    # String types
    assert_column_type(schema["char_col"], ColumnType("char(10)", pl.Utf8))
    assert_column_type(schema["varchar_col"], ColumnType("varchar(255)", pl.Utf8))
    assert_column_type(schema["text_col"], ColumnType("text", pl.Utf8))
    assert_column_type(schema["uuid_col"], ColumnType("uuid", pl.Utf8))

    # Date/time types
    assert_column_type(schema["date_col"], ColumnType("date", pl.Date))
    assert_column_type(schema["time_col"], ColumnType("time without time zone", pl.Time))
    assert_column_type(schema["timestamp_col"], ColumnType("timestamp without time zone", pl.Datetime))
    assert_column_type(schema["timestamp_tz_col"], ColumnType("timestamp with time zone", pl.Datetime(time_zone = "UTC")))
    assert_column_type(schema["interval_col"], ColumnType("interval", pl.Duration))

    # Special types
    assert_column_type(schema["bool_col"], ColumnType("boolean", pl.Boolean))
    assert_column_type(schema["binary_col"], ColumnType("bytea", pl.Binary))
    assert_column_type(schema["json_col"], ColumnType("json", pl.Utf8))
    assert_column_type(schema["jsonb_col"], ColumnType("jsonb", pl.Utf8))

    # Array types
    assert_column_type(schema["int_array"], ColumnType("integer[]", pl.List(pl.Int32)))
    assert_column_type(schema["text_array"], ColumnType("text[]", pl.List(pl.Utf8)))
    assert_column_type(schema["float_array"], ColumnType("float[]", pl.List(pl.Float64)))

    # Enum types
    assert_column_type(schema["status"], ColumnType("status", pl.Utf8))




def test_type_overrides():
    """Test that type overrides work correctly"""
    # Override date and time types to be strings
    schema = SchemaMapping(
        Model,  # pyright: ignore[reportArgumentType]
        type_overrides={
            "integer": pl.Utf8,
            "date": pl.Utf8,
        }
    )

    assert_column_type(schema["int_col"], ColumnType("integer", pl.Utf8))
    assert_column_type(schema["date_col"], ColumnType("date", pl.Utf8))
