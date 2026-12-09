"""Errors that should reach the user as a clear message, not a traceback."""


class TeamformError(Exception):
    """Bad input or an assignment that cannot satisfy the rules."""
