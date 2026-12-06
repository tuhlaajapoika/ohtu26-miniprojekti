class UserQuitException(Exception):
    """An exception raised when the user chooses to quit the application."""


class DoiNotFoundError(Exception):
    """Raised when no reference is found with the given DOI."""


class DoiServiceError(Exception):
    """Raised when the DOI service cannot be reached or gives an invalid answer."""
