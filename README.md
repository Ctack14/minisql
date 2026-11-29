# MiniSQL

A small SQL query engine. It runs queries from just a terminal prompt against CSV files.

Built two times for CS 4450 at Utah Valley University (2026).
- First build in Python (Imperative), Then again in SML (Functional) to showcase the differences between the two approaches.


Goal:

```sql
SELECT name, abv FROM cocktails WHERE spirit = 'gin' ORDER BY abv DESC LIMIT 5
```

## Status

Python build complete.
SML build: values datatype, CSV loader, Lexer, and Parser are complete.
Next up is the executor and command line.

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
minisql data                    # run the engine
python -m pytest                # run the Python unit tests
pdoc minisql -o docs/python     # generate HTML docs from the docstrings
```

### SML version:
Requires SML/NJ. Run this from the repo root:

```
sml
- CM.make "sml/sources.cm";
```
Install the Millet VSCode extension for editor support. `millet.toml` points it to the sources.


## Supported SQL

MiniSQL runs the following against a real csv:

```
SELECT * | expression, expression, ...
FROM table
[WHERE condition]
[ORDER BY column [ASC | DESC]]
[LIMIT whole_number]
[;]
```

- Comparisons: `=`, `!=` / `<>`, `<`, `<=`, `>`, `>=`
- Logic: `AND`, `OR`, `NOT`
- Arithmetic: `+`, `-`, `*`, `/`, and unary minus
- Parentheses for grouping precedence
- Keywords in any case (`select`, `SELECT`, `SeLeCt`)

The SML build only does column names for SELECT, no arithmetic. More details on what was dropped for SML in `NOTES.md`.

## Semantics decisions

- **Column types**: Columns get one type, inferred when the file loads. The check starts with INTEGER for every non-empty
   cell being a whole number, REAL if every non-empty cell is a number, and TEXT otherwise. Python quirks like `1_000`,
   `nan`, and `inf` all count as TEXT.
- **Empty cells -> NULL**: This follows SQL's common convention. Comparisons with NULL is unknown, and WHERE only keeps
   rows that evaluate to true, so NULLs become filtered out. 
- **Names**: Names are case-insensitive. Tables are named after the file, lowercased. (e.g. `cocktails.csv` -> 
   `cocktails`). 
- **Whitespace**: Trimmed around column names and values. SQLite's CSV import keeps it, so the difference here must be
   noted.
- **Comparisons**: INTEGER and REAL compare numerically. TEXT compares by Unicode code point. This means it's 
   case-sensitive and anything uppercase comes before lowercase. This matches SQLite.
- **Number vs. text**: I chose to make this an error since it doesn't make sense in the context of this project.
   SQLite has numbers always compare less than text, so the difference should be noted.
- **Strings and names**: `'single quotes'` will be interpreted as a text value, while `"double quotes"` are column names.
   This is necessary because some headers have spaces. Using two single quotes `'it''s'` will tokenize as `it's`.
- **Not Equal**: Supports both `!=` and `<>`.
- **Operator Precedence**: Follows SQL operator precedence from loosest to tightest. This is handled by methods calling
  each other, not a precedence table.
- **Chaining comparisons**: Chained comparisons are not supported, so `a < b < c` raises an error in both Python and SML.
- **Quoted names**: Columns that are named after a keyword such as `order` must be double-quoted: `"order"`.
- **NULL with AND/OR**: false AND unknown -> false, true OR unknown -> true, anything else with unknown -> unknown
- **Conditions have to be true or false**: This flags `WHERE price` and similar queries as an error. Python catches this in the executor when rows are checked; SML catches it earlier in the parser since the syntax tree keeps conditions and values as separate types. A bare value thus can't be put in a WHERE clause, and it's enforced by the compiler.
- **Division**: INTEGER division rounds towards zero like SQLite (e.g. `-7 / 2` = `-3`). Dividing by 0 -> NULL.


## Showcase queries

- `SELECT name, abv FROM cocktails WHERE spirit = 'gin' ORDER BY abv DESC LIMIT 3`: showcase the whole pipeline
- `SELECT name, garnish FROM cocktails ORDER BY garnish LIMIT 3`: NULL sorting handled by appearing first
- `SELECT name FROM cocktails WHERE method = 'shaken' LIMIT 2 --trace`: Show full trace and early stop on low limit
