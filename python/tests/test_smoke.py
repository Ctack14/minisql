"""
Smoke test for installed package and `minisql` command.
"""

from minisql.__main__ import main


def test_command_runs(capsys):
    exit_code = main([])

    assert exit_code == 0
    assert "minisql" in capsys.readouterr().out
