from crime_platform.extensions import db
from crime_platform.models.database import CrimeRecord
from crime_platform.services.data_service import DataService
from crime_platform.services.model_service import ModelService


def bootstrap_application(app):
    db.create_all()

    data_service = DataService(app.config)
    if not app.config["DATASET_PATH"].exists() or CrimeRecord.query.count() < app.config["RECORD_COUNT"]:
        app.logger.info("Generating and loading crime dataset")
        dataframe = data_service.generate_dataset()
        data_service.persist_to_database(dataframe)

    model_service = ModelService(app.config)
    if not model_service.artifacts_available():
        app.logger.info("Training crime prediction models")
        dataframe = data_service.load_dataframe()
        model_service.train_and_save(dataframe)
