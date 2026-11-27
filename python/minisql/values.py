"""The values themselves, column types, and all the rules to compare them.

Every cell in the table can only have one of 4 types:

SQL:
    INTEGER
    REAL
    TEXT
    NULL

Python:
    `int`
    `float`
    `str`
    `None`

Using standard Python types rather than wrapping them in classes. That follows idiomatic Python, but nothing stops other
code from adding a different kind of object into a row. Only tests can catch that.
"""

import operator
import re
from enum import Enum

from minisql.errors import MiniSQLError

class ColumnType(Enum):
    """Every non-empty cell in a column has one of these types"""

    INTEGER = "INTEGER"
    REAL = "REAL"
    TEXT = "TEXT"

# Regex patterns for integer and real number detection: Python's int() and float() are more permissive than SQL's types.
# Establishing the rule here allows all code to follow the same rules, and the second implementation can match this rule
# clearly.
_INTEGER = re.compile(r"[+-]?[0-9]+") # no digits from other alphabets (١٢)
_REAL = re.compile(r"[+-]?([0-9]+\.[0-9]*|\.[0-9]+|[0-9]+)([eE][+-]?[0-9]+)?")


def infer_type(cells):
    """Decide what type a column is based on the text of all its cells.

    INTEGER if every non-empty cell is a whole number. REAL if they're numbers. TEXT otherwise. Empty cells don't
    contribute to the decision. Empty columns default to TEXT."""

    filled = [cell for cell in cells if cell != ""]
    if not filled:
        return ColumnType.TEXT
    if all(_INTEGER.fullmatch(cell) for cell in filled):    # Integer is most restrictive, check this first
        return ColumnType.INTEGER
    if all(_REAL.fullmatch(cell) for cell in filled):       # Check for real next
        return ColumnType.REAL
    return ColumnType.TEXT                                  # Fallback to text if any cell is not a number


def convert(cell, column_type):
    """Turn a cell's text into the type expected by it's column.

    Empty cells become None (NULL). Callers pass the type `infer_type` to guarantee conversion."""

    if cell == "":
        return None
    if column_type is ColumnType.INTEGER:
        return int(cell)
    if column_type is ColumnType.REAL:
        return float(cell)
    return cell

def type_name(value):
    """Return the SQL name of the type. Helps with error message clarity."""

    if value is None:
        return "NULL"
    if isinstance(value, int):
        return "INTEGER"
    if isinstance(value, float):
        return "REAL"
    return "TEXT"


_COMPARISONS = {
    "=": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}

def compare(op, left, right):
    """Apply a comparison operator.

    Return True or False. If either side is NULL, we'll intentionally return None. SQL treats comparisons with unknown
    values as unknown. (e.g. `NOT unknown` is still unknown, not True.)

    INTEGER and REAL compare so that 4 = 4.0. TEXT uses Unicode code point order, making it case-sensitive. Any TEXT and
    numeric comparison will raise a MiniSQLError."""

    if left is None or right is None:
        return None
    if isinstance(left, str) != isinstance(right, str):
        raise MiniSQLError(f"Cannot compare {type_name(left)} and {type_name(right)}")
    return _COMPARISONS[op](left, right)

def arithmetic(op, left, right):
    """Apply basic arithmetic operators. Null anywhere gives a Null result, TEXT raises an error.

    Two integers give an integer result, `/` rounds towards 0 like SQLite"""
    if left is None or right is None:
        return None
    if isinstance(left, str) or isinstance(right, str):
        raise MiniSQLError(f"Cannot use {op} on {type_name(left)} and {type_name(right)}")
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    if op == "*":
        return left * right
    if right == 0:
        return None # Divide by 0
    if isinstance(left, int) and isinstance(right, int):    # Keep the sign separate from the result for SQL integer division
        quotient = abs(left) // abs(right)
        return quotient if (left < 0) == (right < 0) else -quotient
    return left / right

def negate(value):
    """Apply a unary negation. NULL still gives NULL, and TEXT still raises an error."""
    if value is None:
        return None
    if isinstance(value, str):
        raise MiniSQLError(f"Cannot negate {type_name(value)}")
    return -value