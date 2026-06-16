import numpy as np
import pandas as pd

from crime_platform.extensions import db
from crime_platform.models.database import CrimeRecord


class DataService:
    def __init__(self, config):
        self.config = config
        self.random = np.random.default_rng(config["RANDOM_SEED"])

    def generate_dataset(self):
        n = self.config["RECORD_COUNT"]
        areas = pd.DataFrame([
            ("AC-101", "Central Market", "Mumbai", "Maharashtra", 19.0760, 72.8777, 28600, 42, 0.94),
            ("AC-102", "Harbor Line", "Mumbai", "Maharashtra", 18.9440, 72.8350, 22100, 35, 0.82),
            ("AC-201", "Tech Corridor", "Bengaluru", "Karnataka", 12.9716, 77.5946, 15800, 58, 0.49),
            ("AC-202", "Outer Ring", "Bengaluru", "Karnataka", 13.0358, 77.5970, 18400, 41, 0.67),
            ("AC-301", "Old City", "Delhi", "Delhi", 28.6507, 77.2334, 30200, 38, 0.91),
            ("AC-302", "North Campus", "Delhi", "Delhi", 28.7041, 77.1025, 19400, 62, 0.55),
            ("AC-401", "Riverfront", "Kolkata", "West Bengal", 22.5726, 88.3639, 24200, 44, 0.78),
            ("AC-501", "IT Expressway", "Chennai", "Tamil Nadu", 13.0827, 80.2707, 17600, 54, 0.52),
            ("AC-601", "Financial District", "Hyderabad", "Telangana", 17.3850, 78.4867, 16700, 60, 0.45),
            ("AC-701", "Industrial Belt", "Pune", "Maharashtra", 18.5204, 73.8567, 14100, 47, 0.63),
            ("AC-801", "Transit Hub", "Ahmedabad", "Gujarat", 23.0225, 72.5714, 21100, 40, 0.74),
            ("AC-901", "University Zone", "Jaipur", "Rajasthan", 26.9124, 75.7873, 11600, 51, 0.44),
        ], columns=["area_code", "area_name", "city", "state", "lat", "lon", "density", "police", "base_risk"])

        area_prob = areas["base_risk"].to_numpy()
        area_prob = area_prob / area_prob.sum()
        area_idx = self.random.choice(len(areas), size=n, p=area_prob)
        selected = areas.iloc[area_idx].reset_index(drop=True)

        start = pd.Timestamp("2020-01-01")
        dates = start + pd.to_timedelta(self.random.integers(0, 1826, size=n), unit="D")
        month = dates.month
        year = dates.year
        day = dates.day_name()
        hour = self._weighted_hours(n)
        weather = self._weather(month, n)

        night = ((hour >= 20) | (hour <= 4)).astype(float)
        weekend = day.isin(["Friday", "Saturday", "Sunday"]).astype(float)
        bad_weather = pd.Series(weather).isin(["Rain", "Fog", "Storm"]).astype(float)
        density_norm = selected["density"].to_numpy() / 30000
        police_norm = selected["police"].to_numpy() / 100
        risk = (
            selected["base_risk"].to_numpy() * 0.42
            + night * 0.18
            + weekend * 0.12
            + bad_weather * 0.10
            + density_norm * 0.18
            - police_norm * 0.18
            + self.random.normal(0, 0.05, n)
        )
        risk = np.clip(risk, 0, 1)

        severity = pd.cut(
            risk,
            bins=[-0.01, 0.38, 0.58, 0.76, 1.01],
            labels=["Low", "Medium", "High", "Critical"],
        ).astype(str)

        crime_type, category = self._crime_types(risk, night, n)
        solved_probability = np.clip(0.82 - risk * 0.38 + police_norm * 0.28, 0.18, 0.95)

        dataframe = pd.DataFrame({
            "crime_type": crime_type,
            "crime_category": category,
            "crime_severity": severity,
            "area_code": selected["area_code"].to_numpy(),
            "area_name": selected["area_name"].to_numpy(),
            "latitude": selected["lat"].to_numpy() + self.random.normal(0, 0.018, n),
            "longitude": selected["lon"].to_numpy() + self.random.normal(0, 0.018, n),
            "city": selected["city"].to_numpy(),
            "state": selected["state"].to_numpy(),
            "date": dates.strftime("%Y-%m-%d"),
            "time": [f"{h:02d}:{m:02d}:00" for h, m in zip(hour, self.random.integers(0, 60, size=n))],
            "month": month,
            "year": year,
            "day_of_week": day,
            "weather": weather,
            "population_density": (selected["density"].to_numpy() + self.random.normal(0, 1300, n)).clip(500).astype(int),
            "police_presence": (selected["police"].to_numpy() + self.random.normal(0, 7, n)).clip(1, 100).astype(int),
            "crime_solved_flag": self.random.binomial(1, solved_probability),
            "hour": hour,
        })
        self.config["DATA_DIR"].mkdir(parents=True, exist_ok=True)
        dataframe.to_csv(self.config["DATASET_PATH"], index=False)
        return dataframe

    def persist_to_database(self, dataframe):
        db.session.query(CrimeRecord).delete()
        db.session.commit()
        rows = dataframe.to_dict(orient="records")
        for start in range(0, len(rows), 5000):
            db.session.bulk_insert_mappings(CrimeRecord, rows[start:start + 5000])
            db.session.commit()

    def load_dataframe(self):
        if self.config["DATASET_PATH"].exists():
            return pd.read_csv(self.config["DATASET_PATH"])
        return self.generate_dataset()

    def _weighted_hours(self, n):
        hours = np.arange(24)
        weights = np.array([4, 3, 3, 2, 2, 2, 3, 5, 6, 5, 5, 6, 7, 6, 6, 7, 8, 9, 11, 13, 15, 16, 14, 9], dtype=float)
        return self.random.choice(hours, size=n, p=weights / weights.sum())

    def _weather(self, month, n):
        values = []
        for m in month:
            if m in [6, 7, 8, 9]:
                probs = [0.30, 0.42, 0.08, 0.12, 0.04, 0.04]
            elif m in [4, 5]:
                probs = [0.48, 0.10, 0.04, 0.05, 0.30, 0.03]
            elif m in [12, 1]:
                probs = [0.44, 0.05, 0.24, 0.02, 0.02, 0.23]
            else:
                probs = [0.64, 0.13, 0.08, 0.04, 0.07, 0.04]
            values.append(self.random.choice(["Clear", "Rain", "Fog", "Storm", "Heatwave", "Cold"], p=probs))
        return values

    def _crime_types(self, risk, night, n):
        types = np.array(["Theft", "Assault", "Burglary", "Cyber Fraud", "Robbery", "Vandalism", "Vehicle Crime", "Public Disorder"])
        categories = {
            "Theft": "Property", "Assault": "Violent", "Burglary": "Property", "Cyber Fraud": "Financial",
            "Robbery": "Violent", "Vandalism": "Public Order", "Vehicle Crime": "Property", "Public Disorder": "Public Order"
        }
        result = []
        for r, is_night in zip(risk, night):
            probs = np.array([0.20, 0.10, 0.14, 0.12, 0.08, 0.13, 0.15, 0.08])
            probs += np.array([0.02, 0.08, 0.06, -0.02, 0.10, 0.01, 0.03, 0.04]) * r
            probs += np.array([0.00, 0.03, 0.05, -0.03, 0.07, 0.01, 0.02, 0.03]) * is_night
            probs = np.clip(probs, 0.01, None)
            result.append(self.random.choice(types, p=probs / probs.sum()))
        return result, [categories[item] for item in result]
