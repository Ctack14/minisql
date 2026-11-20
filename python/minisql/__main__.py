"""Entry point for `python -m minisql` and the `minisql` command."""

import argparse
import sys
import time

from minisql.csv_loader import load_tables
from minisql.errors import MiniSQLError
from minisql.lexer import tokenize

def build_parser():
    """Describe command-line arguments"""
    parser = argparse.ArgumentParser(
        prog="minisql",
        description="Run SQl queries against CSV files.",
    )
    parser.add_argument("data_dir", help="folder of .csv files. Each file becomes a table")
    parser.add_argument("-q", "--query", help="SQL query to run. If missing, list the tables")
    parser.add_argument("--trace", action="store_true", help="Prints the output and timing to stderr for each stage.")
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

if __name__ == "__main__":
    sys.exit(main())
