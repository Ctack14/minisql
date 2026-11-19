"""Exceptions for MiniSQl to raise for any problems that occur in the user's data or query."""

class MiniSQLError(Exception):
    """For user input errors (Either bad CSV data or a bad query).

    Explicitly NOT for any bugs within the MiniSQL program. Command line will catch this and print the associated message.
    Other exceptions that escape this are treated as bugs and will be left for a full traceback."""

