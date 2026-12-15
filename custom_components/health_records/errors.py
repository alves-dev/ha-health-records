"""Expected domain errors for WebSocket responses."""


class NotFound(Exception):
    """Requested item does not exist."""


class Conflict(Exception):
    """Optimistic version does not match."""


class InUse(Exception):
    """Item has historical references."""
