"""Entry point for `python -m minisql` and the `minisql` command."""

import argparse
import sys

from minisql.csv_loader import load_tables
from minisql.errors import MiniSQLError

def build_parser():
    """Describe command-line arguments"""
    parser = argparse.ArgumentParser(
        prog="minisql",
        description="Run SQl queries against CSV files.",
    )
    parser.add_argument("data_dir", help="folder of .csv files. Each file becomes a table")
    return parser

def main(argv=None):
    """Run the command and return the exit code (0=success, non-zero=error)"""
    # argv is a parameter (rather than reading sys.argv in here) so tests can
    # call main() with a made-up command line and never start a new process.
    args = build_parser().parse_args(argv)

    try:
        tables = load_tables(args.data_dir)
    except MiniSQLError as error:
        # Keep problems from the user's files as a one-line message not a full traceback.
        print(f"minisql error: {error}", file=sys.stderr)
        return 1

    for table in tables.values():
        print(f"{table.name}: {len(table.rows)} rows, {len(table.columns)} columns")
        for column, column_type in zip(table.columns, table.types):
            print(f"  {column:<10} ({column_type.value})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
