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

---

## 2026-11-27: Executor + Printer

**Built:** 
- `syntax.py`: Dataclasses with the node types for the syntax tree. Every expression is covered by `Literal`, `Column`,
  `Unary`, and `Binary`. The sort column is held by `OrderBy`, which also keeps track of the direction. The whole query 
  is held by a `Select`. `format_expr` shows the grouping of operators using parentheses.
- `parser.py`: The actual parser. It has one method for each grammar rule, and follows a recursive-descent structure. 
  Checks token order and builds a `Select` from them. Precedence of operators is organized by having methods call each 
  other in the correct precedence order. There's no precedence table or anything.
- `--trace` now prints one clause of the syntax tree per line.


**Python Advantages:**
- `@dataclass` gave each node in `syntax.py` a constructor, `==` and repr for free. `print(select)` prints the entire 
  tree; I didn't need any extra code.
- Grammar rules were easy to put into a single short method. Using the `_match` and `_expect` helper functions made 
  things very intuitive
- Raising exceptions from deep within recursion just jumps straight to `main` without needing checks in between.
- I was able to use the same dictionary trick as I did for the lexer: operator token -> text in the tree. The executor 
  will only have to handle "!=" since `<>` and `!=` both become that one text string.


**Python Disadvantages:**
- Spelling errors on method or attribute names fail when and only when that line actually runs. I had quite a few typos
  (many were just missing an underscore) and Python accepted them until it ran.
- Type hints aren't enforced. I can write `columns: list | None`, but it's basically documentation. It could still hold 
  the wrong thing.


**Imperative vs. functional:**
- I was able to use the same structure as the lexer where I manage one object. The object holds a position that moves 
  forward. The imperative approach has each method return a tree node and consume tokens. The order of calls matters. By
  working out what order the calls need to be in and following that order closely, the parser became pretty easy to 
  write. If you're trying to understand a method, you have to be aware of `self.position` and know where it is when the 
  method is called.
- `while` loops were a great tool for building left grouping trees. I'd just reassign `left` with each pass. For example
  `a - b - c` becomes `(a - b) - c` with two passes. 

**Bugs:** 
- Missing underscores in `self._not_expr()` and `self._product()`
- Naming mismatch: I have a lot of names to keep in my head, and there were a few places that I typed `.op` instead of 
  `.operator`, and other similar typos.
- I skipped parser tests due to time constraints, and a consequence of that was not catching the `not_expr` typo. For a 
  language that doesn't check much before runtime, these tests can be valuable.


**Hours:**
- 10 hours

---

## 2026-11-24: Parser

**Built:** 
- `executor.py` to scan, filter, sort, limit, and project results. Column names are handled before any rows.
- `printer.py` to build aligned tables for printing and to support the `--csv` option.
- `values.py` updated to include `arithmetic` and `negate`.

**Python Advantages:**
- Using `sorted()` with the key sorted on any column groups NULLS first with only one line
- Exiting early with LIMIT was easy, I just needed to use `break` in a loop.
- the `csv` module helped with handling cells containing commas

**Python Disadvantages:**
- `bool` is a subclass of `int`. This meant type checks had to test for bool first
- `//` rounds down, not towards zero. This differed from what's expected of SQL so I had to handle integer division
- 


**Imperative vs. functional:**
- `execute` just reassigns `rows` after each stage. This makes it easy to read and time
- Using an early stop means the filter has to be aware of LIMIT which makes stages not totally independent
- Name resolution uses in place edits to the parser's tree


**Hours:**
- ~ 5 hours