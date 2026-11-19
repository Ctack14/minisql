"""Loads CSV files -> MiniSQL in-memory tables.

Python has the built-in `csv` module which easily handles csv syntax, including line endings. This module uses that, and
then decides the column names, types, and values of the data."""

import csv
from pathlib import Path

from minisql.errors import MiniSQLError
from minisql.values import convert, infer_type

class Table:
    """A table, fully in memory.

    Rows contain a list of values. The order is the same as `columns`. Lists are used for performance reasons, they're
    faster dictionaries per row. `column_index` can be used to find the position of a column by name."""

    def __init__(self, name, columns, types, rows):
        self.name = name
        """Table name: lowercase without `.csv`"""
        self.columns = columns
        """Column names as they appear in the header"""
        self.types = types
        """A `ColumnType` for each column."""
        self.rows = rows
        """A list of rows. Each row is a list of values."""
        self._positions = {column.lower(): i for i, column, in enumerate(columns)}

    def column_index(self, name):
        """Return the position of `name` for a column"""

        try:
            return self._positions[name.lower()]
        except KeyError:
            raise MiniSQLError(f"Column '{name}' not found in table '{self.name}'") from None # None hides the KeyError

    def __repr__(self):
        return f"Table({self.name!r}, {len(self.rows)} rows)"

def load_table(path):
    """Read a CSV file into a `Table` object named after the file.

    The first line with content is the header. Every other line containing values must have the same number of values.
    The surrounding whitespace is trimmed from cells and from the column names."""

    path = Path(path)
    header = None
    rows = []
    try:
        # the csv module handles line endings, so we use newline="". utf-8-sig handles the BOM if it exists (added by
        # Excel during file save).
        with open(path, newline="", encoding="utf-8-sig") as file:
            reader = csv.reader(file)
            for row in reader:
                if not row: # skip empty lines, csv returns []
                    continue
                cells = [cell.strip() for cell in row]
                if header is None:
                    header = cells
                elif len(cells) != len(header):
                    raise MiniSQLError(f"{path.name}, line {reader.line_num}: "
                                       f"Expected {len(header)} values, found {len(cells)}")
                else:
                    rows.append(cells)
    except UnicodeDecodeError:
        raise MiniSQLError(f"{path.name}: File is not valid UTF-8 text") from None
    except csv.Error as error:
        raise MiniSQLError(f"{path.name}, line {reader.line_num}: {error}") from None

    if header is None:
        raise MiniSQLError(f"{path.name}: Empty file")
    _check_header(header, path.name)

    # Inference waits until the entire file has been read since the type of a column is determined by all values in it.
    types = []
    for position in range(len(header)):
        types.append(infer_type([row[position] for row in rows]))

    # Convert the values in place, no second copy is built
    for row in rows:
        for position, column_type in enumerate(types):
            row[position] = convert(row[position], column_type)

    return Table(path.stem.lower(), header, types, rows)


def _check_header(header, file_name):
    """Rejects any blank or repeated column names. Queries couldn't refer to these so they are invalid."""

    seen = set()
    for name in header:
        if name == "" or not name:
            raise MiniSQLError(f"{file_name}: Blank column name in header")
        if name.lower() in seen:
            raise MiniSQLError(f"{file_name}: Duplicate column name '{name}' in header")
        seen.add(name.lower())

def load_tables(directory):
    """Load all `.csv` files in `directory` into the dictionary. Keyed by table name."""
    directory = Path(directory) # parameter has no type, must convert to Path for a string or a pathlib.Path object
    if not directory.is_dir():
        raise MiniSQLError(f"not a directory: {directory}")

    tables = {}
    for path in sorted(directory.glob("*.csv")):
        table = load_table(path)
        if table.name in tables:
            raise MiniSQLError(f"Duplicate table name '{table.name}' from file {path.name}")
        tables[table.name] = table

    if not tables:
        raise MiniSQLError(f"no .csv files found in {directory}")
    return tables