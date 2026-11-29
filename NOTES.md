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

## 2026-11-24: Parser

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

## 2026-11-27: Executor + Printer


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


**Imperative vs. functional:**
- `execute` just reassigns `rows` after each stage. This makes it easy to read and time
- Using an early stop means the filter has to be aware of LIMIT which makes stages not totally independent
- Name resolution uses in place edits to the parser's tree


**Hours:**
- ~ 5 hours

---

## 2026-11-28: SML Values, Loader, and Lexer

**Built:** 
- `values.sml`: Contains the value datatype, converters, comparison operators, and an explicit regex
- `errors.sml`: Custom error raising, similar to the python build.
- `csv_loader.sml`: Splits cells apart. It's aware of quotes and how to handle them. It builds tables of vectors.
- `lexer.sml`: Uses pattern matching to get tokens from the query text.
- The project uses CM to build.


**SML Advantages:**
- `datatype value` enforces the four value types possible at compile time. SML checks that all cases handle NULL. In python, tests would be required to identify a fifth type of value trying to sneak in.
- Two-charater symbols are easy to grab with pattern matching.
- `converterFor` just returns the conversion function needed, keeping things modular.


**SML Disadvantages:**
- No built-in SML library for dealing with CSV files. I had to take the time to write a splitter function
- Third party libraries may exist for regular expressions, but none are built in. My number rule is enforced by hand written checks.
- Getting used to building lists backwards and reversing them took a while. Added developer time
- REPL prints exception names, not the message


**Imperative vs. functional:**
- There aren't any loops in SML. I tried not to fight the language, but there were times where it made sense to have something similar to a loop. I used recursive functions with a parameter tracking progress
- Nothing is changed in place, each step builds entirely new data. Even using `trim` only creates a view (like with `Substring`) and `Substring.string` copies it out as a new string.
- No moving position in the lexer, functions just operate on what they're given. Calls consume some of the characters and then the next call gets the characters left over.

**Bugs:** 
- I don't usually use VS code (switched to it for SML) and I didn't realize files had to be saved so I got the no module exports error
- In the CSV loader I had strings ("\"" and ".") instead of character literals (#"\"" and #"."). Strings and Chars can't be compared without extra work
- In my the `csv_loader.sml` I tried using the file name as the returned name for `load_table`. This included the extension which wouldn't let `FROM cocktails` find the file. I had to separate the file name from the extension.
- I had typed "None" instead of "NONE" and it compiled anyway! SML treated it as a variable, and because of this the `SOME` would never run. It did give a warning that the match was redundant which is how I found it.


**Hours:**
- 11 hours


---


## 2026-11-29: Parser

**Built:** 
- `syntax.sml`: Builds the datatypes for the syntax tree. It contains: `operand` (literal value or column), `comparison`, and `cond` (comparisons through AND, OR, or NOT). The whole query is contained in a `select` record composed of these parts. Values and conditions are kept separate unlike `syntax.py` which keeps everything as one kind of expression
- `parser.sml`: It has the same layers as `parser.py`. Uses recursive descent to go from loosest -> tightest binding (OR -> AND -> NOT -> comparisons). All functions return the section that it parsed as well as the remaining tokens. The remaining tokens are passed to the next function until the EOF is reached. Error messages are the same as `parser.py` but the caret was dropped.


**SML Advantages:**
- `WHERE price` can be easily caught by the parser instead of having to handle it at the executor. Since a `cond` can't contain a plain value, a tree with one can't be built.
- Pattern matching was actually super useful. It replaced the python functions: `_peek`, `_match`, and `_expect`. The entire ORDER BY turned into six lines of code including error cases.
- `:>` hides the helper functions with a signature. It's enforced by the compiler unlike python, in which `_...` is just a convention.
- Typos failing at runtime in python are compile errors in SML. With Millet installed, it becomes easy to find these before getting to deep. (For example I had square brackets instead of parentheses in `expected` and when I saved the file I caught it immediately.)


**SML Disadvantages:**
- Since Tokens can hold things like `NUMBER`, which could hold a `real`, we can't use `=` to compare tokens. Every check required pattern matching.
- The token list had to be passed around by hand through functions. This opens room for developer error. In a situation like the manager `parse` function, it may be easy to pass the wrong list somewhere (rest3 instead of rest4). It would still compile since both are a `Token list`.
- Adding the caret like I had in the Python error handling is expensive in SML. Same with any other shared state. In Python I could just read the `self.position`, but in SML I'd have to pass a position to the input and output of every function as the token list traveled around.


**Imperative vs. functional:**
- In `parser.py` I was able to use `self.position` to move through tokens. In SML the functions return the tokens they didn't use, and `parse` manages where the remaining tokens go next.
- Passing the leftover tokens in this way is cheap in SML since no copy is made to pass the tail of a list.
- The `while` loops in python used to build left-grouped trees turn into recursive `loop` helpers in SML. These helpers pass `left` forward instead of reassigning.

**Bugs:** 
- In the parser, declaring `parseOr`, `parseAnd` etc. all with their own `fun` declaration wouldn't compile. Since they call each other, I had to switch to using `and` so they could see each other.
- Many many typos and syntax errors.
- I often forgot to add the remaining `tokens` or `rest` to the return value of a function. 
- When using a `case` inside a function definition with multiple branches, the `case` needs to be enclosed in parentheses or it will interpret the `|...` as another case arm. I didn't initially realize this in `parsePrimary` and got a confusing error message: 
`Error: syntax error: replacing  EQUALOP with  DARROW`. Wrapping in parentheses fixes this.
- In `parseColumns` I didn't wrap the returned `names` in `SOME`, which gave me a result type mismatch. Since the first clause returned NONE, every clause needs to return an option.

**Hours:**
- ~11 hours