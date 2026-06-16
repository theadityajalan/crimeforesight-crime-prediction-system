import json

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from crime_platform.extensions import db
from crime_platform.models.database import ModelMetric
from crime_platform.utils.exceptions import PredictionError


class ModelService:
    categorical_features = ["crime_type", "area_code", "city", "state", "day_of_week", "weather"]
    numeric_features = ["month", "hour", "population_density", "police_presence"]
    target = "crime_severity"

    def __init__(self, config):
        self.config = config
        self.artifact_dir = config["ARTIFACT_DIR"]
        self.metrics_path = self.artifact_dir / "model_metrics.json"
        self.encoder_path = self.artifact_dir / "label_encoder.joblib"
        self.best_model_path = self.artifact_dir / "best_model.joblib"

    def artifacts_available(self):
        return self.metrics_path.exists() and self.encoder_path.exists() and self.best_model_path.exists()

    def train_and_save(self, dataframe):
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        df = dataframe.sample(min(len(dataframe), self.config["TRAINING_SAMPLE_SIZE"]), random_state=self.config["RANDOM_SEED"])
        X = df[self.categorical_features + self.numeric_features]
        label_encoder = LabelEncoder()
        y = label_encoder.fit_transform(df[self.target])

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.22, stratify=y, random_state=42)
        models = {
            "XGBoost": XGBClassifier(
                n_estimators=90, max_depth=5, learning_rate=0.08, subsample=0.9,
                colsample_bytree=0.9, objective="multi:softprob", eval_metric="mlogloss",
                random_state=42, n_jobs=2
            ),
            "Random Forest": RandomForestClassifier(n_estimators=120, max_depth=16, random_state=42, n_jobs=2),
            "Decision Tree": DecisionTreeClassifier(max_depth=12, random_state=42),
        }

        metrics = []
        best_name = None
        best_score = -1
        best_pipeline = None

        for name, estimator in models.items():
            preprocessor = ColumnTransformer([
                ("categorical", OneHotEncoder(handle_unknown="ignore"), self.categorical_features),
                ("numeric", StandardScaler(), self.numeric_features),
            ])
            pipeline = Pipeline([("preprocessor", preprocessor), ("classifier", estimator)])
            pipeline.fit(X_train, y_train)
            predictions = pipeline.predict(X_test)
            metric = {
                "model_name": name,
                "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
                "precision": round(float(precision_score(y_test, predictions, average="weighted", zero_division=0)), 4),
                "recall": round(float(recall_score(y_test, predictions, average="weighted", zero_division=0)), 4),
                "f1_score": round(float(f1_score(y_test, predictions, average="weighted", zero_division=0)), 4),
                "confusion_matrix": confusion_matrix(y_test, predictions).astype(int).tolist(),
                "feature_importance": self._feature_importance(pipeline),
            }
            metrics.append(metric)
            joblib.dump(pipeline, self.artifact_dir / f"{name.lower().replace(' ', '_')}.joblib")
            if metric["f1_score"] > best_score:
                best_name = name
                best_score = metric["f1_score"]
                best_pipeline = pipeline

        joblib.dump(best_pipeline, self.best_model_path)
        joblib.dump(label_encoder, self.encoder_path)
        with open(self.metrics_path, "w", encoding="utf-8") as file:
            json.dump({"best_model": best_name, "classes": label_encoder.classes_.tolist(), "metrics": metrics}, file, indent=2)
        self._persist_metrics(metrics)
        return metrics

    def metrics(self):
        if self.metrics_path.exists():
            with open(self.metrics_path, "r", encoding="utf-8") as file:
                return json.load(file)
        records = ModelMetric.query.order_by(ModelMetric.f1_score.desc()).all()
        return {"best_model": records[0].model_name if records else None, "metrics": [self._record_to_dict(item) for item in records]}

    def predict(self, payload):
        if not self.artifacts_available():
            raise PredictionError("Model artifacts are not available.")
        model = joblib.load(self.best_model_path)
        encoder = joblib.load(self.encoder_path)
        frame = pd.DataFrame([payload])[self.categorical_features + self.numeric_features]
        proba = model.predict_proba(frame)[0]
        index = int(proba.argmax())
        severity = encoder.inverse_transform([index])[0]
        confidence = round(float(proba[index]) * 100, 2)
        risk_score = self._risk_score(severity, confidence, payload)
        return {
            "predicted_severity": severity,
            "confidence": confidence,
            "risk_score": risk_score,
            "risk_level": self._risk_level(risk_score),
            "probabilities": {label: round(float(value) * 100, 2) for label, value in zip(encoder.classes_, proba)},
        }

    def _feature_importance(self, pipeline):
        classifier = pipeline.named_steps["classifier"]
        preprocessor = pipeline.named_steps["preprocessor"]
        names = preprocessor.get_feature_names_out()
        values = getattr(classifier, "feature_importances_", None)
        if values is None:
            return []
        pairs = sorted(zip(names, values), key=lambda item: item[1], reverse=True)[:12]
        return [{"feature": name.replace("categorical__", "").replace("numeric__", ""), "importance": round(float(value), 4)} for name, value in pairs]

    def _persist_metrics(self, metrics):
        ModelMetric.query.delete()
        for metric in metrics:
            db.session.add(ModelMetric(
                model_name=metric["model_name"],
                accuracy=metric["accuracy"],
                precision=metric["precision"],
                recall=metric["recall"],
                f1_score=metric["f1_score"],
                confusion_matrix=json.dumps(metric["confusion_matrix"]),
                feature_importance=json.dumps(metric["feature_importance"]),
            ))
        db.session.commit()

    def _record_to_dict(self, record):
        return {
            "model_name": record.model_name,
            "accuracy": record.accuracy,
            "precision": record.precision,
            "recall": record.recall,
            "f1_score": record.f1_score,
            "confusion_matrix": json.loads(record.confusion_matrix),
            "feature_importance": json.loads(record.feature_importance),
        }

    def _risk_score(self, severity, confidence, payload):
        base = {"Low": 25, "Medium": 50, "High": 75, "Critical": 92}.get(severity, 45)
        night_bonus = 8 if int(payload["hour"]) >= 20 or int(payload["hour"]) <= 4 else 0
        density_bonus = min(int(payload["population_density"]) / 50000 * 10, 10)
        police_offset = min(int(payload["police_presence"]) / 100 * 12, 12)
        return round(max(1, min(99, base + confidence * 0.08 + night_bonus + density_bonus - police_offset)), 2)

    def _risk_level(self, score):
        if score >= 78:
            return "High"
        if score >= 52:
            return "Medium"
        return "Low"
