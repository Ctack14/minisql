"""Tests type inference, conversion, and comparison rules"""

import pytest

from minisql.errors import MiniSQLError
from minisql.values import ColumnType, compare, convert, infer_type

def test_whole_numbers_to_integer_column():
    assert infer_type(["0", "1", "-2", "+67", "0676767"]) is ColumnType.INTEGER

def test_one_decimal_to_real_column():
    assert infer_type(["1", "2.5"]) is ColumnType.REAL

def test_real_for_short_and_scientific_forms():
    assert infer_type(["1e3", ".5", "2.", "-1.5E-2"]) is ColumnType.REAL

def test_one_word_to_text_column():
    assert infer_type(["1", "gin"]) is ColumnType.TEXT

def test_empty_cells_dont_vote():
    assert infer_type(["", "4", ""]) is ColumnType.INTEGER

def test_no_values_to_text_column():
    assert infer_type(["", ""]) is ColumnType.TEXT


@pytest.mark.parametrize("cell", ["1_000", "nan", "inf", "0x1F", "1,000", "١٢"])
def test_regex_handles_python_wrongly_accepted_numbers(cell):
    assert infer_type([cell]) is ColumnType.TEXT


def test_convert_produces_typed_values():
    assert convert("67", ColumnType.INTEGER) == 67
    assert isinstance(convert("67", ColumnType.INTEGER), int)
    assert convert("1.75", ColumnType.REAL) == 1.75
    assert convert("gin", ColumnType.TEXT) == "gin"

def test_empty_cell_converts_to_null_in_any_column():
    for column_type in ColumnType:
        assert convert("", column_type) is None

def test_integers_and_reals_compar_numerically():
    assert compare("=", 4, 4.0) is True
    assert compare("<", 3, 3.5) is True
    assert compare(">=", 2.5, 3) is False

def test_text_comp_is_case_sensitive():
    assert compare("=", "Gin", "gin") is False
    assert compare("<", "Z", "a") is True

def test_comp_with_null_is_unknown():
    assert compare("=", None, 1) is None
    assert compare("<", 1, None) is None
    assert compare(">", None, None) is None
    assert compare("!=", None, "tequila oooohh") is None

def test_comparing_numbers_and_text_is_error():
    with pytest.raises(MiniSQLError, match="INTEGER and TEXT"):
        compare("=", 5, "5")
