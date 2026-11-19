"""Tests for reading CSV files into tables."""

from pathlib import Path

import pytest

from minisql.csv_loader import load_table, load_tables
from minisql.errors import MiniSQLError
from minisql.values import ColumnType

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def write(folder, name, text):
    """Create a small CSV file for one test and return its path."""
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


def test_loads_name_columns_types_and_rows(tmp_path):
    path = write(tmp_path, "Drinks.csv", "name,abv,price\nNegroni,24.0,14\nDaiquiri,15.5,12\n")

    table = load_table(path)

    assert table.name == "drinks"
    assert table.columns == ["name", "abv", "price"]
    assert table.types == [ColumnType.TEXT, ColumnType.REAL, ColumnType.INTEGER]
    assert table.rows == [["Negroni", 24.0, 14], ["Daiquiri", 15.5, 12]]


def test_quoted_cell_keeps_its_comma(tmp_path):
    path = write(tmp_path, "d.csv", 'name,garnish\nOld Fashioned,"orange twist, cherry"\n')
    assert load_table(path).rows == [["Old Fashioned", "orange twist, cherry"]]


def test_empty_cell_becomes_null(tmp_path):
    path = write(tmp_path, "d.csv", "name,garnish\nDaiquiri,\n")
    assert load_table(path).rows == [["Daiquiri", None]]


def test_windows_line_endings_and_excel_marker(tmp_path):
    path = tmp_path / "d.csv"
    path.write_bytes(b"\xef\xbb\xbfname,abv\r\nNegroni,24\r\n")

    table = load_table(path)

    assert table.columns == ["name", "abv"]
    assert table.rows == [["Negroni", 24]]


def test_blank_lines_are_skipped(tmp_path):
    path = write(tmp_path, "d.csv", "name,abv\n\nNegroni,24\n\n")
    assert load_table(path).rows == [["Negroni", 24]]


def test_whitespace_around_cells_is_trimmed(tmp_path):
    path = write(tmp_path, "d.csv", " name , abv\n Negroni , 24 \n")

    table = load_table(path)

    assert table.columns == ["name", "abv"]
    assert table.rows == [["Negroni", 24]]


def test_wrong_cell_count_reports_the_line(tmp_path):
    path = write(tmp_path, "d.csv", "a,b\n1,2\n3\n")
    with pytest.raises(MiniSQLError, match="line 3: Expected 2 values, found 1"):
        load_table(path)


def test_repeated_column_name_is_rejected(tmp_path):
    path = write(tmp_path, "d.csv", "name,Name\nx,y\n")
    with pytest.raises(MiniSQLError, match="Duplicate column name"):
        load_table(path)


def test_empty_file_is_rejected(tmp_path):
    path = write(tmp_path, "d.csv", "")
    with pytest.raises(MiniSQLError, match="Empty file"):
        load_table(path)


def test_column_lookup_ignores_case(tmp_path):
    table = load_table(write(tmp_path, "d.csv", "name,ABV\nNegroni,24\n"))

    assert table.column_index("abv") == 1
    with pytest.raises(MiniSQLError, match="Column 'proof' not found"):
        table.column_index("proof")


def test_load_tables_names_each_table_after_its_file(tmp_path):
    write(tmp_path, "cocktails.csv", "name\nNegroni\n")
    write(tmp_path, "Inventory.csv", "item\nCampari\n")
    write(tmp_path, "notes.txt", "not a table")

    tables = load_tables(tmp_path)

    assert sorted(tables) == ["cocktails", "inventory"]


def test_load_tables_needs_at_least_one_csv(tmp_path):
    with pytest.raises(MiniSQLError, match="no .csv files"):
        load_tables(tmp_path)


def test_demo_data_has_the_expected_types():
    table = load_table(DATA_DIR / "cocktails.csv")

    assert table.columns == ["name", "spirit", "method", "glass", "abv", "price", "garnish"]
    assert table.types == [
        ColumnType.TEXT,
        ColumnType.TEXT,
        ColumnType.TEXT,
        ColumnType.TEXT,
        ColumnType.REAL,
        ColumnType.INTEGER,
        ColumnType.TEXT,
    ]
