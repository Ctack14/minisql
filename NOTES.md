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
