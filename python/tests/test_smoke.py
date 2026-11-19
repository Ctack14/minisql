"""
Smoke test for installed package and `minisql` command.
"""

from minisql.__main__ import main


def test_command_summarizes_each_table(tmp_path, capsys):
    (tmp_path / "drinks.csv").write_text("name,abv\nNegroni,24.0\n", encoding="utf-8")

    exit_code = main([str(tmp_path)])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "drinks: 1 rows" in output
    assert "abv" in output and "REAL" in output

def test_bad_folder_does_not_crash(tmp_path, capsys):
    exit_code = main([str(tmp_path / "missing")])

    assert exit_code == 1
    assert "minisql error: not a directory" in capsys.readouterr().err