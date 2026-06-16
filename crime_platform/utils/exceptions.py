class AppError(Exception):
    status_code = 500
    message = "Application error"

    def __init__(self, message=None, status_code=None, details=None):
        super().__init__(message or self.message)
        self.message = message or self.message
        self.status_code = status_code or self.status_code
        self.details = details or {}


class ValidationError(AppError):
    status_code = 400
    message = "Validation failed"


class PredictionError(AppError):
    status_code = 500
    message = "Prediction failed"
