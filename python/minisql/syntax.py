"""
The Syntax Tree for the Parser.

The parser builds objects out of tokens to be read by the executor. This file just holds the different kinds of nodes in
the tree, each with fields for the nodes below it.
"""

from dataclasses import dataclass

@dataclass
class Literal:
    """A number or a string from the query: `20`, `6.7`, `'mezcal'`."""

    value: object
    """value can be int, float, or str"""


@dataclass
class Column:
    """Represents the column names used in expressions"""

    name: str
    """The name of the column"""
    position: int
    """Holds where the name starts in the query so it can be pointed to later"""
    index: int | None = None
    """The position of the column in each row. Left blank (None) by the parser and gets filled in by the executor"""

@dataclass
class Unary:
    """Operator with only one operand"""

    operator: str
    """Not or -"""
    operand: object
    """What the operator applies to"""

@dataclass
class Binary:
    """Operator between two operands"""

    operator: str
    """Can be: OR, AND, =, !=, < <=, >, >=, +, -, *, /"""
    left: object
    """The left expression"""
    right: object
    """The right expression"""

@dataclass
class OrderBy:
    """Handles the 'ORDER BY' clause"""

    column: Column
    """One column to sort by"""
    descending: bool
    """False is default (ASC). True on DESC."""

@dataclass
class Select:
    """The entire query."""

    columns: list | None
    """Expressions after SELECT. `None` will be treated as `SELECT *`"""
    table: str
    """The table name, comes after `FROM`"""
    table_position: int
    """Holds the start of the table name in the query so it can be pointed to later."""
    where: object | None
    """The condition referenced by `WHERE`"""
    order_by: OrderBy | None
    """`ORDER BY` clause"""
    limit: int | None
    """The number referenced by `LIMIT`"""


def format_expr(expr):
    """
    Puts parentheses around each operator to show how the parser groups expressions. Everything is written out in text.
    """

    if isinstance(expr, Literal):
        return repr(expr.value)
    if isinstance(expr, Column):
        return expr.name
    if isinstance(expr, Unary):
        if expr.operator == "NOT":
            return f"(NOT {format_expr(expr.operand)})"
        return f"-{format_expr(expr.operand)}"
    if isinstance(expr, Binary):
        return f"({format_expr(expr.left)} {expr.operator} {format_expr(expr.right)})"
    raise TypeError(f"Not an expression: {expr!r}")

