from crime_platform.extensions import db


class CrimeRecord(db.Model):
    __tablename__ = "crime_records"

    id = db.Column(db.Integer, primary_key=True)
    crime_type = db.Column(db.String(64), nullable=False, index=True)
    crime_category = db.Column(db.String(64), nullable=False, index=True)
    crime_severity = db.Column(db.String(24), nullable=False, index=True)
    area_code = db.Column(db.String(12), nullable=False, index=True)
    area_name = db.Column(db.String(80), nullable=False, index=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    city = db.Column(db.String(64), nullable=False, index=True)
    state = db.Column(db.String(64), nullable=False, index=True)
    date = db.Column(db.String(16), nullable=False, index=True)
    time = db.Column(db.String(16), nullable=False)
    month = db.Column(db.Integer, nullable=False, index=True)
    year = db.Column(db.Integer, nullable=False, index=True)
    day_of_week = db.Column(db.String(16), nullable=False, index=True)
    weather = db.Column(db.String(24), nullable=False)
    population_density = db.Column(db.Integer, nullable=False)
    police_presence = db.Column(db.Integer, nullable=False)
    crime_solved_flag = db.Column(db.Integer, nullable=False, index=True)
    hour = db.Column(db.Integer, nullable=False, index=True)


class ModelMetric(db.Model):
    __tablename__ = "model_metrics"

    id = db.Column(db.Integer, primary_key=True)
    model_name = db.Column(db.String(80), nullable=False, unique=True)
    accuracy = db.Column(db.Float, nullable=False)
    precision = db.Column(db.Float, nullable=False)
    recall = db.Column(db.Float, nullable=False)
    f1_score = db.Column(db.Float, nullable=False)
    confusion_matrix = db.Column(db.Text, nullable=False)
    feature_importance = db.Column(db.Text, nullable=False)
