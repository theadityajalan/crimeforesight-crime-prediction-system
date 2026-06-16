from flask import Blueprint, current_app, request

from crime_platform.services.analytics_service import AnalyticsService
from crime_platform.services.hotspot_service import HotspotService
from crime_platform.services.model_service import ModelService
from crime_platform.utils.responses import api_response
from crime_platform.utils.validators import validate_prediction_payload


api_bp = Blueprint("api", __name__)


@api_bp.get("/health")
def health():
    return api_response({"service": "Crime Intelligence API", "ready": True})


@api_bp.get("/kpis")
def kpis():
    service = AnalyticsService(current_app.config)
    return api_response(service.kpis())


@api_bp.get("/analytics")
def analytics():
    service = AnalyticsService(current_app.config)
    return api_response(service.chart_payload())


@api_bp.get("/hotspots")
def hotspots():
    service = HotspotService(current_app.config)
    return api_response({"hotspots": service.hotspots()})


@api_bp.get("/model-performance")
def model_performance():
    service = ModelService(current_app.config)
    return api_response(service.metrics())


@api_bp.post("/predict")
def predict():
    payload = validate_prediction_payload(request.get_json(silent=True) or {})
    service = ModelService(current_app.config)
    prediction = service.predict(payload)
    current_app.logger.info("Prediction generated for area %s with %s risk", payload["area_code"], prediction["risk_level"])
    return api_response(prediction, "Prediction generated")
