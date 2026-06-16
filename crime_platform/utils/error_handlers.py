from crime_platform.utils.exceptions import AppError
from crime_platform.utils.responses import error_response


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        app.logger.exception(error.message)
        return error_response(error.message, error.status_code, error.details)

    @app.errorhandler(404)
    def handle_not_found(error):
        return error_response("The requested resource was not found.", 404)

    @app.errorhandler(500)
    def handle_internal_error(error):
        app.logger.exception("Unhandled server error")
        return error_response("Internal server error", 500)
