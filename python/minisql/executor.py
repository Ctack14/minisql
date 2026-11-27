"""The Executor. It takes the parsed query from the parser and runs it against a csv table.

Each clause goes through the same pipeline: filter(WHERE), sort(ORDER BY), limit(LIMIT), and project(SELECT).

"""

import time
from dataclasses import dataclass

from minisql.errors import MiniSQLError, error_at
from minisql.syntax import Binary, Column, Literal, Unary, format_expr
from minisql.values import arithmetic, compare, negate, type_name

_ARITHMETIC = {"+", "-", "*", "/"}

@dataclass
class Result:
    """The returned headers and rows from a query"""
    columns: list
    """One header for each output column"""
    rows: list
    """A list of values, follows the order of the columns"""


def execute(select, tables, query, on_stage=None):
    """Select from the tables and return the results

    `on_stage` can be given to be called after each stage. It's used by `--trace` to print so that the executor doesn't
    have to.
    """
    table = tables.get(select.table.lower())
    if table is None:
        raise error_at(query, select.table_position, f"no table '{select.table}'")
    _resolve_names(select, table, query)

    started = time.perf_counter()
    rows = table.rows
    _report(on_stage, "scan", table.columns, rows, started)

    if select.where is not None:
        # Without an order_by, select only needs the first `LIMIT` matches. Early stop is possible
        stop_after = select.limit if select.order_by is None else None
        started = time.perf_counter()
        total = len(rows)
        rows, scanned = filter_rows(rows, select.where, stop_after)
        note = None
        if scanned < total:
            note = f"Stopped early, scanned {scanned} rows out of {total}"
        _report(on_stage, "filter", table.columns, rows, started, note)

    if select.order_by is not None:
        started = time.perf_counter()
        rows = sort_rows(rows, select.order_by)
        _report(on_stage, "sort", table.columns, rows, started)

    if select.limit is not None:
        started = time.perf_counter()
        rows = rows[:select.limit]
        _report(on_stage, "limit", table.columns, rows, started)

    started = time.perf_counter()
    if select.columns is None:
        columns = list(table.columns) # SELECT * just hands all rows over
    else:
        columns = [_header(expr) for expr in select.columns]
        rows = project_rows(rows, select.columns)
    _report(on_stage, "project", columns, rows, started)
    return Result(columns, rows)


def _resolve_names(select, table, query):
    """Before reading any of the rows, store the column's row position on the column."""
    expressions = list(select.columns or [])
    if select.where is not None:
        expressions.append(select.where)
    if select.order_by is not None:
        expressions.append(select.order_by.column)
    for expr in expressions:
        _resolve(expr, table, query)

def _resolve(expr, table, query):
    """Fill in `index` inside `expr` for each column"""
    if isinstance(expr, Column):
        try:
            expr.index = table.column_index(expr.name) # in place modification of the parser tree
        except MiniSQLError:
            # add a position to point to the query: `from None` discards any attached error so this one replaces it.
            raise error_at(query, expr.position, f"no column {expr.name} in table {table.name}") from None
    elif isinstance(expr, Unary):
        _resolve(expr.operand, table, query)
    elif isinstance(expr, Binary):
        _resolve(expr.left, table, query)
        _resolve(expr.right, table, query)

def filter_rows(rows, condition, stop_after=None):
    """Filters rows based on `condition`, keep if true. NULL values are unknown and treated as false. stop_after is an
    optional early stop"""
    kept = []
    scanned = 0
    for row in rows:
        if stop_after is not None and len(kept) >= stop_after:
            break # LIMIT 0 scans nothing
        scanned += 1
        if _condition(condition, row, "WHERE") is True:
            kept.append(row)
    return kept, scanned

def sort_rows(rows, order_by):
    """Sorts rows on the `ORDER BY` column."""
    index = order_by.column.index
    # `sorted()` builds a new list. If there's no WHERE, list.sort() reorders the table
    # Python doesn't compare None with real values, so compare True and False first to sort missing values
    return sorted(rows, key=lambda row: (row[index] is not None, row[index]), reverse=order_by.descending)

def project_rows(rows, expressions):
    """Builds the output rows with one value per SELECT"""
    result = []
    for row in rows:
        result.append([evaluate(expr, row) for expr in expressions])
    return result

def evaluate(expr, row):
    """get the value of `expr` for a row. True, False, or None (unknown) for comparisons."""
    if isinstance(expr, Column):
        return row[expr.index]
    if isinstance(expr, Literal):
        return expr.value
    if isinstance(expr, Binary):
        if expr.operator == "AND":
            left = _condition(expr.left, row, "AND")
            if left is False:
                return False
            right = _condition(expr.right, row, "AND")
            if right is False:
                return False
            return None if left is None or right is None else True
        if expr.operator == "OR":
            left = _condition(expr.left, row, "OR")
            if left is True:
                return True
            right = _condition(expr.right, row, "OR")
            if right is True:
                return True
            return None if left is None or right is None else False
        left = evaluate(expr.left, row)
        right = evaluate(expr.right, row)
        if expr.operator in _ARITHMETIC:
            return arithmetic(expr.operator, left, right)
        return compare(expr.operator, left, right)
    if isinstance(expr, Unary):
        if expr.operator == "NOT":
            value = _condition(expr.operand, row, "NOT")
            return None if value is None else not value
        return negate(evaluate(expr.operand, row))
    raise TypeError(f"Not an expression: {expr!r}")

def _condition(expr, row, context):
    """`expr` needs to give True, False, or None. things like `WHERE price` should be identified as an error"""
    value = evaluate(expr, row)
    if value is None or isinstance(value, bool):
        return value
    raise MiniSQLError(f"{context} needs a true or false condition but got {type_name(value)} {value!r}")

def _header(expr):
    """Returns the output header of an expression. Either the column's name or the expression itself"""
    if isinstance(expr, Column):
        return expr.name
    return format_expr(expr)

def _report(on_stage, stage, columns, rows, started, note=None):
    """If there's an `on_stage`, pass the finished stage to it"""
    if on_stage is not None:
        on_stage(stage, columns, rows, started, note)