class NotFoundError(Exception):
    """What the caller asked for does not exist; the API serves it as a 404 problem.

    The message is the problem's detail, in sentence case.
    """
