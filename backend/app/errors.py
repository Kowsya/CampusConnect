class DomainError(Exception):
    """A business-rule failure with a safe, user-facing message."""

    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
