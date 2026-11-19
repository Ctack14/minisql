# MiniSQL

A small SQL query engine. It runs queries from just a terminal prompt against CSV files.

Built two times for CS 4450 at Utah Valley University (2026).
- First build in Python (Imperative), Then again in SML (Functional) to showcase the differences between the two approaches.


Goal:

```sql
SELECT name, abv FROM cocktails WHERE spirit = 'gin' ORDER BY abv DESC LIMIT 5
```

## Status

Project skeleton built for Python. 

## Setup

Requires Python 3.10 or newer and git.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ./python pytest pdoc
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ./python pytest pdoc
```

Once your environment is active, run the following:

```
minisql                         # run the engine
pytest                          # run the Python unit tests
pdoc minisql -o docs/python     # generate HTML docs from the docstrings
```


## Supported SQL

None yet

## Semantics decisions

None yet

## Showcase queries

None yet
