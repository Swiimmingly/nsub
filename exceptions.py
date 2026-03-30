


class AppError(Exception):
    """Base class for all app exceptions. Never raise this directly."""
    def __init__(self, message: str, status_code: int = 400):
        self.message     = message
        self.status_code = status_code
        super().__init__(self.message)


class ValidationError(AppError):
    """Raised when user input fails validation."""
    def __init__(self, message: str):
        super().__init__(message, status_code=400)


class NotFoundError(AppError):
    """Raised when a requested resource doesn't exist in the DB."""
    def __init__(self, message: str):
        super().__init__(message, status_code=404)


class AuthError(AppError):
    """Raised when authentication or authorization fails."""
    def __init__(self, message: str):
        super().__init__(message, status_code=401)


class ConflictError(AppError):
    """Raised when an action conflicts with existing state (e.g. duplicate subscription)."""
    def __init__(self, message: str):
        super().__init__(message, status_code=409)