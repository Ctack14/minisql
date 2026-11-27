"""Takes a `minisql.executor.Result` and aligns it as a text table or CSV (`--csv`)."""

import csv

def format_value(value):
    """How values should be formatted to match SQLite. NULL -> `NULL`. True/False -> 1/0"""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    return str(value)

def format_table(columns, rows):
    """Makes it pretty! Includes a header, dashed rule, and one line per row of an aligned table."""
    texts = [[format_value(value) for value in row] for row in rows]
    widths = [len(name) for name in columns]
    for row in texts:
        for position, text in enumerate(row):
            widths[position] = max(widths[position], len(text))

    lines = []
    for line in [columns, ["-" * width for width in widths]] + texts:
        padded = [text.ljust(width) for text, width in zip(line, widths)]
        lines.append(" ".join(padded).rstrip())
    return lines

def print_table(result, file):
    """Print the `result` as an aligned table with the row count"""
    for line in format_table(result.columns, result.rows):
        print(line, file=file)
    count = len(result.rows)
    print(f"({count} row{'' if count == 1 else 's'})", file=file) # Handle plurals

def print_csv(result, file):
    """Prints `result` as a CSV. NULL becomes an empty cell. Easy comparison with ML"""
    writer = csv.writer(file, lineterminator="\n") # Align different OS systems to be consistent
    writer.writerow(result.columns)
    for row in result.rows:
        writer.writerow(["" if value is None else format_value(value) for value in row])