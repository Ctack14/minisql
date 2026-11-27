"""Entry point for `python -m minisql` and the `minisql` command."""

import argparse
import sys
import time

from minisql.csv_loader import load_tables
from minisql.errors import MiniSQLError
from minisql.lexer import tokenize
from minisql.parser import parse
from minisql.syntax import format_expr
from minisql.executor import execute
from minisql.printer import format_table, print_csv, print_table

def build_parser():
    """Describe command-line arguments"""
    parser = argparse.ArgumentParser(
        prog="minisql",
        description="Run SQl queries against CSV files.",
    )
    parser.add_argument("data_dir", help="folder of .csv files. Each file becomes a table")
    parser.add_argument("-q", "--query", help="SQL query to run. If missing, list the tables")
    parser.add_argument("--trace", action="store_true", help="Prints the output and timing to stderr for each stage.")
    parser.add_argument("--csv", action="store_true", help="Print results as a CSV")
    return parser

def main(argv=None):
    """Run the command and return the exit code (0=success, non-zero=error)"""
    # argv is a parameter (rather than reading sys.argv in here) so tests can
    # call main() with a made-up command line and never start a new process.
    args = build_parser().parse_args(argv)

    try:
        started = time.perf_counter()
        tables = load_tables(args.data_dir)
        if args.trace:
            _trace_heading("load", f"{len(tables)} table(s)", started)

        if args.query is None:
            _print_summary(tables)
            return 0
        started = time.perf_counter()
        tokens = tokenize(args.query)
        if args.trace:
            _trace_heading("tokens", len(tokens), started)
            _trace_tokens(tokens)
        started = time.perf_counter()
        select = parse(tokens, args.query)
        if args.trace:
            _trace_heading("syntax tree", "1 query", started)
            _trace_tree(select)

        on_stage = _trace_stage if args.trace else None
        result = execute(select, tables, args.query, on_stage)
        if args.csv:
            print_csv(result, sys.stdout)
        else:
            print_table(result, sys.stdout)
    except MiniSQLError as error:
        # Keep problems from the user's files as a one-line message not a full traceback.
        print(f"minisql error: {error}", file=sys.stderr)
        return 1
    return 0


def _print_summary(tables):
    for table in tables.values():
        print(f"{table.name}: {len(table.rows)} rows, {len(table.columns)} columns")
        for column, column_type in zip(table.columns, table.types):
            print(f"  {column:<10} ({column_type.value})")

def _trace_heading(stage, count, started):
    """Prints a heading that traces a stage's production and time"""

    milliseconds = (time.perf_counter() - started) * 1000
    print (f"== {stage}: {count} in {milliseconds:.2f} milliseconds ==", file=sys.stderr)

def _trace_tokens(tokens):
    """Traces the staring position, kind, and value of each token"""

    print(f"   {'pos':>4}  {'kind':<10} value", file=sys.stderr)
    for token in tokens:
        value = "" if token.value is None else repr(token.value)
        print(f"   {token.position:>4}  {token.kind.name:<10} {value}", file=sys.stderr)

def _trace_tree(select):
    """Print one clause of the parsed query per line. Expression grouping is shown through parentheses"""
    if select.columns is None:
        columns = "*"
    else:
        columns = ", ".join(format_expr(col) for col in select.columns)
    print(f"  SELECT   {columns}", file=sys.stderr)
    print(f"  FROM     {select.table}", file=sys.stderr)
    if select.where is not None:
        print(f"  WHERE    {format_expr(select.where)}", file=sys.stderr)
    if select.order_by is not None:
        direction = "DESC" if select.order_by.descending else "ASC"
        print(f"  ORDER BY {select.order_by.column.name} {direction}", file=sys.stderr)
    if select.limit is not None:
        print(f"  LIMIT    {select.limit}", file=sys.stderr)

def _trace_stage(stage, columns, rows, started, note):
    """Prints details from one stage of the executor. Includes the row count and time as well as the first few rows."""
    count = len(rows)
    _trace_heading(stage, f"{count} row{'' if count == 1 else 's'}", started)
    if note is not None:
        print(f"  {note}", file=sys.stderr)
    for line in format_table(columns, rows[:5]): # First 5 lines to get a basic picture
        print (f"  {line}", file=sys.stderr)
    if count > 5:
        print(f"  ... {count - 5} more", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
