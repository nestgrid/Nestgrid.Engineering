"""Stable failure classification, independent of providers."""

class EOSValidationError(ValueError):
    def __init__(self, message: str, code: str = "invalid-config"):
        super().__init__(message)
        self.code = code
