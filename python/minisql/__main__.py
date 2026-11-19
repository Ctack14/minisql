"""Entry point for `python -m minisql` and the `minisql` command."""

import sys


def main(argv=None):
    # argv is a parameter (rather than reading sys.argv in here) so tests can
    # call main() with a made-up command line and never start a new process.
    print("minisql: no engine yet. Step 0 only proves the project runs.")

    # The return value becomes the process exit code: 0 means success. The
    # shared test harness will rely on this to tell a good run from an error.
    return 0


if __name__ == "__main__":
    sys.exit(main())
