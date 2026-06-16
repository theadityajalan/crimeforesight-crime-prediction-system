from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from crime_platform.services.data_service import DataService


class HotspotService:
    def __init__(self, config):
        self.data_service = DataService(config)

    def hotspots(self):
        df = self.data_service.load_dataframe()
        grouped = df.groupby(["area_code", "area_name", "city", "state"]).agg(
            latitude=("latitude", "mean"),
            longitude=("longitude", "mean"),
            total_cases=("crime_type", "size"),
            severe_cases=("crime_severity", lambda s: int(s.isin(["High", "Critical"]).sum())),
            avg_density=("population_density", "mean"),
            avg_police=("police_presence", "mean"),
            solved_rate=("crime_solved_flag", "mean"),
        ).reset_index()

        features = grouped[["total_cases", "severe_cases", "avg_density", "avg_police", "solved_rate"]].copy()
        features["avg_police"] = -features["avg_police"]
        features["solved_rate"] = -features["solved_rate"]
        scaled = StandardScaler().fit_transform(features)
        grouped["cluster"] = KMeans(n_clusters=3, random_state=42, n_init=10).fit_predict(scaled)
        grouped["risk_score"] = (
            grouped["total_cases"] / grouped["total_cases"].max() * 45
            + grouped["severe_cases"] / grouped["severe_cases"].max() * 35
            + grouped["avg_density"] / grouped["avg_density"].max() * 12
            + (1 - grouped["solved_rate"]) * 8
        ).round(2)

        grouped["risk_level"] = grouped["risk_score"].apply(self._level)
        grouped = grouped.sort_values("risk_score", ascending=False)
        return grouped.to_dict(orient="records")

    def _level(self, score):
        if score >= 75:
            return "High"
        if score >= 52:
            return "Medium"
        return "Low"
