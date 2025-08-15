import pytest
from gemini_py_core.utils.errors import (
    ForbiddenError,
    UnauthorizedError,
    BadRequestError,
    get_error_message
)

def test_custom_errors():
    with pytest.raises(ForbiddenError):
        raise ForbiddenError("You shall not pass")

    with pytest.raises(UnauthorizedError):
        raise UnauthorizedError("You are not authorized")

    with pytest.raises(BadRequestError):
        raise BadRequestError("Bad request")

def test_get_error_message():
    # Test with standard Exception
    err = Exception("standard error")
    assert get_error_message(err) == "standard error"

    # Test with custom Exception
    custom_err = ForbiddenError("custom error")
    assert get_error_message(custom_err) == "custom error"

    # Test with non-error object
    obj = {"message": "not an error"}
    assert get_error_message(obj) == str(obj)
