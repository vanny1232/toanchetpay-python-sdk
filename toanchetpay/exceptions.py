class ToanchetPayException(RuntimeError):
    """Base exception for SDK errors."""


class ValidationException(ToanchetPayException):
    pass


class HttpException(ToanchetPayException):
    def __init__(self, message: str, status_code: int = 0):
        super().__init__(message)
        self.status_code = status_code


class ApiException(ToanchetPayException):
    def __init__(self, api_code: int, api_message: str):
        super().__init__(f"ACLEDA API error [{api_code}]: {api_message}")
        self.api_code = api_code
        self.api_message = api_message
