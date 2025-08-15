"""
Custom error types for the application.
"""

class ForbiddenError(Exception):
    pass

class UnauthorizedError(Exception):
    pass

class BadRequestError(Exception):
    pass

def get_error_message(error: object) -> str:
    """Gets a string representation of an error."""
    if isinstance(error, Exception):
        return str(error)
    try:
        return str(error)
    except Exception:
        return "Failed to get error details"

# The to_friendly_error function will be more complex and will depend on the
# specific exceptions raised by the google-generativeai library.
# I will add a placeholder for now and implement it when it's needed by another module.

def to_friendly_error(error: object) -> object:
    """
    Converts low-level SDK errors to more specific, friendly error types.
    Placeholder for now. Will be implemented by inspecting google.api_core.exceptions.
    """
    # Example of what this might look like:
    # from google.api_core import exceptions
    # if isinstance(error, exceptions.PermissionDenied):
    #     return ForbiddenError(get_error_message(error))
    # if isinstance(error, exceptions.Unauthenticated):
    #     return UnauthorizedError(get_error_message(error))
    return error
