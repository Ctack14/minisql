# Development notes

Log notes with dates to use in the paper. These are just raw notes, unpolished.

## 2026-11-15: Setup Environment, testing, package building

**Built:** The Repo skeleton, virtual environment, and an editable install of `minisql` package.
Built a placeholder for minisql and did a smoke test to verify that the import works.

**Python Advantages:**
- Packages are just folders with `__init__.py`. By adding `__main__.py` it becomes runnable with `python -m minisql`.
- I didn't need to configure anything for testing, it found the test from the file and function names alone.
- pdoc made documentation -> html super easy. Just one command.

**Python Disadvantages:**
- Getting `import minisql` took a .toml, an editable install, and a virtual environment.
- Setup commands are different for Windows and MacOS.
- Not a lot of checking before run time, which is why the smoke test was important. 

**Bugs:** 
None yet

---

## 2026-11-18: Values and CSV loading

**Built:** 
- `values.py` which contains four different value types, type inference for columns, and comparison rules 
between types. Handles NULL values as well. 
- `csv_loader.py` which uses python's `csv` module to load a CSV file into a `Table` object.
- `cocktails.csv` with some test data
- Tests to cover the values, csv loading, table summaries, and error handling.

**Python Advantages:**
- Python's `csv` module was really convenient for handling quoted commas, and line-ending differences between different
    operating systems.
- Python's `int`, `float`, `str`, and `None` types didn't require much work to be interpreted as SQL values. 
- Converting a table in place only took one nested loop. Nothing was copied since conversions happened in place.

**Python Disadvantages:**
- `int()` and `float()` accept values like `1_000`, `nan`, and `inf`, which should not be accepted as INTEGER or REAL
   values by SQL. I had to make a regex to filter those out.
- There isn't any enforcing of type safety for cell type. Any object could go in a row, only tests could pick that up.

**Imperative vs. functional:**
- In-place conversion and tracking line numbers inside the `for` loop was very easy imperatively.
- I expect that using a `datatype` would be helpful since it makes the four value types explicit. The compiler would
  also provide warnings if a `case` forgot `Null`.

**Bugs:** 
- Typos lol. I'm so used to AI assisted code completion, this is making me rethink my skills as a developer :-0
- I tried comparing ColumnType.INTEGER == "INTEGER", but obviously the Enum isn't equal to its text.

**Hours:**
- About 5 hours working time