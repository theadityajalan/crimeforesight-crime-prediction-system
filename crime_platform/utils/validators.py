from crime_platform.utils.exceptions import ValidationError


ALLOWED_WEATHER = {"Clear", "Rain", "Fog", "Storm", "Heatwave", "Cold"}
ALLOWED_DAYS = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"}


def validate_prediction_payload(payload):
    required = [
        "crime_type", "area_code", "city", "state", "month", "hour", "day_of_week",
        "weather", "population_density", "police_presence"
    ]
    missing = [field for field in required if field not in payload or payload[field] in ("", None)]
    if missing:
        raise ValidationError("Missing required prediction fields.", details={"missing": missing})

    month = int(payload["month"])
    hour = int(payload["hour"])
    density = int(payload["population_density"])
    police = int(payload["police_presence"])

    if not 1 <= month <= 12:
        raise ValidationError("Month must be between 1 and 12.")
    if not 0 <= hour <= 23:
        raise ValidationError("Hour must be between 0 and 23.")
    if not 500 <= density <= 50000:
        raise ValidationError("Population density must be between 500 and 50000.")
    if not 1 <= police <= 100:
        raise ValidationError("Police presence must be between 1 and 100.")
    if payload["weather"] not in ALLOWED_WEATHER:
        raise ValidationError("Unsupported weather value.")
    if payload["day_of_week"] not in ALLOWED_DAYS:
        raise ValidationError("Unsupported day of week.")

    cleaned = dict(payload)
    cleaned["month"] = month
    cleaned["hour"] = hour
    cleaned["population_density"] = density
    cleaned["police_presence"] = police
    return cleaned
