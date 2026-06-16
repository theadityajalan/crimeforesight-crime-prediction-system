from flask import Flask

from config import Config
from crime_platform.extensions import db
from crime_platform.api.routes import api_bp
from crime_platform.web.routes import web_bp
from crime_platform.services.bootstrap_service import bootstrap_application
from crime_platform.utils.error_handlers import register_error_handlers
from crime_platform.utils.logging_config import configure_logging


def create_app(config_class=Config):
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_class)

    configure_logging(app)
    for path in (app.config["DATA_DIR"], app.config["ARTIFACT_DIR"], app.config["LOG_PATH"].parent):
        path.mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api")
    register_error_handlers(app)

    with app.app_context():
        bootstrap_application(app)

    return app
