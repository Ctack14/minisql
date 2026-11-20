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

---

## 2026-11-19: Lexer

**Built:** 
- `lexer.py`: Takes a query in text form and converts it into tokens. Tokens have explicit types: Keywords, names, 
   numbers, strings, symbols, EOF. An EOF token sits on the end.
- `error_at` (in `errors.py`): Displays a query that has an issue, and puts a caret under the position of the problem.
- `-q` and `--trace` as command line arguments: The tracing prints to stderr to keep stdout clean for results.
- Light testing for lexer errors and token types.

**Python Advantages:**
- Slicing past the end of a string is protected behavior, it just returns what's there. I didn't need to implement any 
  bounds check.
- Using a dict from the symbol text to the token kind allows for one line lookup of symbols. Adding `<>` was only one entry.
- Using `auto()` from `Enum` with `@dataclass` provided token types and a token object with very minimal boilerplate.
- `repr()` allowed for easy tracing. Text becomes `'67'` while numbers become `67`, pretty useful for telling them apart.

**Python Disadvantages:**
- `"" in "+-"` evaluates to True. What the hell? My check to test if we were past the end would have matched every string
  check. Using a set solved this.
- `str.isdigit()` and `isalpha()` both accept a wide range of alphabets, so I had to explicitly state ASCII sets.
- Nothing stops typos for the types of tokens until runtime. Tests can catch it with added developer time.

**Imperative vs. functional:**
- The lexer is just one object with a position that moves. Every `_read_` method mutates `self.pos` and appends something
  to `self.tokens`. The shared state needs to be correct for methods to work properly, but it was pretty easy to write.

**Bugs:** 
- I was getting the `Token` field confused when I originally named it `type` instead of `kind`. I made the change 
  because python has a `type()` function, and it just seemed to make more sense, but I had already started using `token.kind`
  `--trace` was crashing as a result since I tried to access the `.kind` attribute. Easy fix
- I developed from my mac this step, and the `pytest` terminal command was running pytest from a separate python install,
  not the venv. This gave me a `No module named 'minisql'` even though the venv was active and the package was installed.
  Running `python -m pytest` fixed this issue and used the venv's python.
- With `_DIGITS` as a string instead of a set, `"" in "0123456789"` returns True. A set must be used here since `_peek()`
  returns `""` at the end of the query.

**Hours:**
- 9 hours (some off and on while at work)