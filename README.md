# MiniSQL

A small SQL query engine. It runs queries from just a terminal prompt against CSV files.

Built two times for CS 4450 at Utah Valley University (2026).
- First build in Python (Imperative), Then again in SML (Functional) to showcase the differences between the two approaches.


Goal:

```sql
SELECT name, abv FROM cocktails WHERE spirit = 'gin' ORDER BY abv DESC LIMIT 5
```

## Status

Parser complete. The tokens from the query are built into a syntax tree. `--trace` shows how tokens are grouped using 
parentheses. Executor up next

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


## Supported SQL

The parser now accepts the following:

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
- **Chaining comparisons**: Chained comparisons are not supported, so `a < b < c` raises an error. 
- **Quoted names**: Columns that are named after a keyword such as `order` must be double-quoted: `"order"`.


## Showcase queries

None yet
