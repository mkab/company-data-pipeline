DATABASE_UNREACHABLE_DETAIL = "The database is unreachable"


class NotFoundError(Exception):
    """What the caller asked for does not exist; the API serves it as a 404 problem.

    The message is the problem's detail, in sentence case.
    """


class DatabaseUnreachableError(Exception):
    """The database did not answer; the API serves it as a 503 problem."""

    def __init__(self) -> None:
        super().__init__(DATABASE_UNREACHABLE_DETAIL)
