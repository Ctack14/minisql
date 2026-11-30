# MiniSQL: A simple query engine in two paradigms

**Caden Atack** - CS 4450, UVU - November 2026

## Introduction
MiniSQL is a small SQL query engine. It takes SQL queries from the command line and runs them against CSV files. It's been built in two different programming styles. The first build was in Python, chosen for its imperative style. The second build was in Standard ML (SML/NJ) for it's functional style. While the Python build is fully complete, the SML build currently implements only the first three stages of the pipeline (CSV loader, lexer, and parser). The executor and printer were not finished in time, and so this paper will focus on what exists in both languages to best highlight the differences between the two languages. This way I can use real code for a side-by-side comparison.

In essence, this project resulted in two major takeaways: SML made it difficult to write a program with errors, and Python made it easy to manage shared state and control flow. The datatypes + compiler and pattern matching caught issues early, and the explicit nature of these features helped SML force a "correct" program. On the other hand, the shared mutable state, loops, and extensive standard library made moving through data in Python much more intuitive to write.

## The Project

MiniSQL supports the following subset of SQL:

```
SELECT * | column, column, ...
FROM table
[WHERE condition]
[ORDER BY column [ASC | DESC]]
[LIMIT whole_number]
[;]
```

Conditions can contain comparisons: `=`, `!=` / `<>`, `<`, `<=`, `>`, `>=`.
These comparisons can be combined with `AND`, `OR`, `NOT`, and can be grouped with parentheses. While Python supports arithmetic and expressions in the `SELECT` list, SML currently does not. 

### The Pipeline

Queries go through 5 distinct stages:
1. **CSV loader:** Takes each CSV file and converts it to a table in memory. It infers the type of each column as an INTEGER, REAL, or TEXT. Empty cells are handled by converting to NULL.
2. **Lexer:** Takes the text from a query and breaks it down into tokens. These tokens are: keywords, names, numbers, strings, and symbols. Tokens get passed to the parser.
3. **Parser:** Takes the tokens from the lexer and builds a syntax tree out of them. This process checks the basic grammar of the query.
4. **Executor:** Takes the syntax tree and runs it agains the table (from CSV loader). It resolves the column names, scans, filters, sorts, limits, and finally projects the rows.
5. **Printer:** Takes the result from Executor and prints it either as an aligned text table or as a CSV.

#### Test Data
24-rows, 7-columns of cocktails.

## Advantages of Standard ML

### Static typing can prevent the building of "bad programs"

A great example of this appeared in the syntax tree. In Python, all nodes in a tree are one type of expression. A `WHERE` clause is simply: `where: object | None` and the type hints are not enforced. This means anything could fit there, and the parser wouldn't see any issue. A query such as `SELECT name FROM cocktails WHERE price` doesn't get caught in the Python version until the executor has to explicitly check for the type:
```python
def _condition(expr, row, context):
    value = evaluate(expr, row)
    if value is None or isinstance(value, bool):
        return value
    raise MiniSQLError(f"{context} needs a true or false condition ...")
```

---
In SML, values and conditions are kept as their own types:

```sml
datatype operand = Lit of Values.value | Col of string

datatype cond =
    Cmp of comparison * operand * operand
    | And of cond * cond
    | Or of cond * cond
    | Not of cond
```

Query records keep the WHERE section of a query in a `whereClause` field. This field has the type `cond option`, and looking at the previous code snippet, we can see that the only way to build a `cond` using values (which become operands) is through `Cmp`, requiring a comparison operator. Bare columns have the type `operand`, not `cond`, so it's not possible to build a tree with `WHERE price`. The very structure of the syntax tree causes the query to be rejected, but in the SML build, it happens before any data is touched. No extra checking code is needed.

A similar idea can be explored with values. The datatype `datatype value = INTEGER of int | REAL of real | TEXT of string | NULL` explicitly lists all the possible value types. Compilers warn whenever `case` expressions don't handle one of these possibilities. This type of check doesn't come with a typical Python program; separate tests would be required to catch a fifth type trying to sneak into a row.

---

### Pattern matching replaces layers of helper functions

When building the Python parser, I needed to create a set of helper methods to move through tokens. These helpers: `_peek`, `_advance`, `_at`, `_match`, and `_expect` took about 30 lines, and a bit of careful thinking. Even using these helpers, parsing `ORDER BY` takes nine lines, carefully calling the helpers in the correct order. For the SML build, all it took was 6 lines of pattern matching. These lines handle the entire `ORDER BY` clause, including the error cases:

```sml
fun parseOrderBy (ORDER :: BY :: IDENT name :: DESC :: rest) = (SOME (name, true), rest)
    | parseOrderBy (ORDER :: BY :: IDENT name :: ASC :: rest) = (SOME (name, false), rest)
    | parseOrderBy (ORDER :: BY :: IDENT name :: rest) = (SOME (name, false), rest)
    | parseOrderBy (ORDER :: BY :: rest) = expected "Name" rest
    | parseOrderBy (ORDER :: rest) = expected "BY after ORDER" rest
    | parseOrderBy tokens = (NONE, tokens)
```

Patterns are a natural fit for pulling exactly the expected tokens, in order. This makes the code read almost exactly like the grammar. Matching two character symbols in the lexer like `<>` or `>=` was the same.

### The compiler caught mistakes early, before runtime

Throughout the project I made many typos, as can be expected. In Python, many of these only failed when the line that contained them actually ran. Missing underscores and name mismatches flew under the radar until I those lines ran. Extensive test cases would need to be built to catch these errors in Python. SML, on the other hand, catches these types of mistakes at compile time. With the Millet extension in VS Code, all I had to do was save the file for them to become obvious. A few examples from my working notes:

- I had typed "None" instead of "NONE" and it compiled anyway! SML treated it as a variable, and because of this the `SOME` would never run. It did give a warning that the match was redundant which is how I found it.
- In `parseColumns` I didn't wrap the returned `names` in `SOME`, which gave me a result type mismatch. Since the first clause returned NONE, every clause needs to return an option.
- In the parser, declaring `parseOr`, `parseAnd` etc. all with their own `fun` declaration wouldn't compile. Since they call each other, I had to switch to using `and` so they could see each other.

Privacy is dealt with differently between the two languages as well. SML enforces it, so when I sealed the parser with `structure Parser :> PARSER`, only `parse` and `parseSql` are visible from outside the module. The compiler actually enforces this. In contrast, using an leading underscore is only a convention. I was easily able to expose the private `_Parser` class to pdoc with a single line (`__all__`). This was actually convenient for my slides, but shows how the boundary doesn't really exist past convention.

## Advantages of Python

### A shared mutable state simplified parsing and errors

The Python build's parser is one class (`_Parser`) and a moving position. All the methods within this class advance `self.position`. This made iterating through a list of tokens and handling each section of the query very intuitive. Additionally, handling errors with `error_at` uses the position to draw a caret underneath the problematic token. 
For example:
```
minisql error: expected BY after ORDER but found 'abv' at position 54
  SELECT name FROM cocktails WHERE spirit = 'gin' ORDER abv
                                                        ^
```

In contrast, SML doesn't have any shared variable it can move around. Each function responsible for parsing part of the syntax tree had to return a pair instead: what it parsed, and the rest of the unused tokens. The managing `parse` function had to thread the leftover tokens through each function by manually. I named them `rest0` through `rest5` throughout all the steps of the process. This works, but isn't as natural for a beginner, and opens up more room for error: accidentally passing `rest2` where `rest3` should go still compiles, since both are a `Token list`. The error only appears at runtime, and due to the nature of the error, the message is often confusing. This is a clear example of a time when SML's compiler isn't always helpful.

### Loops, early exits, and updates in-place were an obvious fit to the problem

The loops that Python offers perfectly matched how I thought about the parsing problem. Building left-grouped trees meant keeping a variable (`left`) and reassigning it on each iteration of a while loop. For example `a AND b AND c` handles the first AND and reassigns left: `(a AND b) AND c`.
Here's a snippet of the code:
```python
def _and_expr(self):
    left = self._not_expr()
    while self._match(TokenType.AND):
        left = Binary("AND", left, self._not_expr())
    return left
```

Since SML doesn't have loops, I had to approach the problem in a different way. Each loop became a local recursive helper which passed `left` on as an argument rather than reassigning it in-place. On this note, getting used to building lists backwards and then reversing them took a significant amount of time, although once it clicks, it's a non-issue.

The executor was another prime example of loops making life easy. Creating an early-stop optimization based on `LIMIT` only took a single `break` inside the filter loop. 
For yet another exmaple, we can look at the resolution of column names in Python. Before the executor reads any rows, it looks up the column positions once, and then writes those positions directly into the parser's tree (`expr.index = table.column_index(expr.name)`). Now whenever we need to evaluate a row, its as simple as `row[expr.index]`. 
If we try to accomplish something like this in SML, we run into an issue. SML cannot modify the tree once its been built. To accomplish the same behavior, my plan was to create closures from each condition, looking up the column positions upon creation. The closures could reuse them for each row. The result would ultimately be the same, but a second pass over the tree would be required, and it has the added complexity of functions returning functions instead of Python's one assignment. 

### Python's standard library and tooling

Python's `csv` module made operating system's differing line deliminators and quoted commas incredibly easy to work with. SML doesn't have any built-in CSV library, so I had to write the splitter by hand. 
Additionally, Python's regular expressions made it easy to reject numbers formatted in ways that Python's `int()` or `float()` accept, but SQL should not accept. Examples include `1_000`, `nan`, or `inf`. Again, SML doesn't have a built-in regex library so I had to write those rules as their own checks. `pdoc` also generated clean HTML documentation right from my docstrings with one simple command. 

There are some problems that came along with Python's flexibility that I must mention here. `"" in "0123456789"` is `True`, which did not match my intended behavior. An end-of-input check in the Python lexer was broken by this, and I had to switch to a set to fix it. Other miscellaneous issues arose, such as `//` rounding down, not towards zero, but these quirks were easy to fix. It's important to note, however, that these types of errors only revealed themselves when running the code.

## Imperative vs. Functional Design

The two builds ultimately had a similar structure, but the data flow differed. In Python, the lexer and parser are each an object with a moving position. The methods associated with them consume tokens as a side effect, and knowing where `self.position` is when these methods are called usually tells you what you need to know to understand them. Contrasting this design, SML cannot change items in place, so functions have to return both the work they did, and the rest of the list that still needs to be worked on. The caller is responsible for threading that list through to the next function call. Individual functions became easier to understand on their own (no knowledge of `self.position` required), but wiring the steps together becomes a new responsibilty for the programmer.

Exceptions were used for error handling in both versions. Documentation was also generated for both, but in different ways. For Python, I took advantage of `pdoc`, which formats the docstrings I wrote in the code. Nothing in pdoc checks the accuracy of these comments. SML doens't have any documentation generator, so I printed the signature of each module into `docs/sml/interfaces.txt`. Since the signatures come from the actual types, they are accurate.

Finally, I compared error messages between the two builds. I ran 14 problematic queries through each parser to compare the messages. 9 of 14 had the same message. 3 of the differences were due to the extra Python support in arithmetic and expressions. The other 2 were more interesting, and came from the differences in design. As I noted earlier, `WHERE price` is caught early in SML by the parser, and late in Python by the executor. The other difference is when dealing with chained comparisons. One semantics decision I made was to exclude chained comparisons, since they often lead to ambiguity in queries. The error message for a comparison like `abv < 20 < 30` is much more helpful in Python than in SML. This is because when Python reads a comparison, it `_peek`s at the what comes next, and if it's another comparsion it can give an error message specific to that situation. It is  one benefit of all the helper functions I had to write to move through tokens in the parser. It's important to note that this last difference comes from what I chose to implement, not a limit of SML, although the work required when writing Python encouraged me to make that check.


## Conclusion

Building this engine twice in these two languages showed that each paradigm is strong in its own way. Different parts of the program benefited from each style. The algebraic datatypes, pattern matching, and strict compiler from SML were very useful in describing structure. The clear examples of this are in the syntax tree and grammar. Entire categories of bugs became compiler errors, and some queries become impossible to represent, so certain errors are caught earlier than Python. On the other hand, the mutable state, loops, and extensive standard library were extremely helpful in moving through the data. This was shown in tracking a shared state position, incrementally building results, early-stop optimization, and filling in information discovered later. If I were to re-create this project, I'd love to utilize the strict typing of SML for the syntax tree, while taking advantage of Python's loops for moving parts and data traversal.
