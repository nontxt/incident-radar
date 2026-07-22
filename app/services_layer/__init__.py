"""Business rules that sit between the API layer and the database.

The layer is called ``services_layer`` rather than ``services`` because
``Service`` is also a domain entity; the collision confuses readers and
retrieval alike.
"""


class DomainError(Exception):
    """Base class for rule violations the API layer turns into responses."""

    status_code = 400

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class NotFound(DomainError):
    status_code = 404


class Conflict(DomainError):
    status_code = 409


__all__ = ["Conflict", "DomainError", "NotFound"]
