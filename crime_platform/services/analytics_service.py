import pandas as pd

from crime_platform.services.data_service import DataService


class AnalyticsService:
    def __init__(self, config):
        self.data_service = DataService(config)

    def dataframe(self):
        return self.data_service.load_dataframe()

    def kpis(self):
        df = self.dataframe()
        high_risk = df[df["crime_severity"].isin(["High", "Critical"])]
        solved_rate = round(df["crime_solved_flag"].mean() * 100, 2)
        return {
            "total_records": int(len(df)),
            "high_risk_cases": int(len(high_risk)),
            "solved_rate": solved_rate,
            "active_areas": int(df["area_code"].nunique()),
            "critical_delta": round((len(df[df["crime_severity"] == "Critical"]) / len(df)) * 100, 2),
        }

    def chart_payload(self):
        df = self.dataframe()
        return {
            "crime_by_area": self._series(df, "area_name", 10),
            "crime_by_month": self._ordered_months(df),
            "crime_by_day": self._ordered_days(df),
            "crime_by_hour": self._hourly(df),
            "crime_type_distribution": self._series(df, "crime_type", 8),
            "crime_severity_distribution": self._series(df, "crime_severity", 4),
            "hotspot_ranking": self._hotspot_ranking(df),
            "recent_cases": df.sort_values("date", ascending=False).head(15).to_dict(orient="records"),
        }

    def _series(self, df, column, limit):
        counts = df[column].value_counts().head(limit)
        return {"labels": counts.index.tolist(), "values": counts.astype(int).tolist()}

    def _ordered_months(self, df):
        counts = df.groupby("month").size().reindex(range(1, 13), fill_value=0)
        labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        return {"labels": labels, "values": counts.astype(int).tolist()}

    def _ordered_days(self, df):
        order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        counts = df.groupby("day_of_week").size().reindex(order, fill_value=0)
        return {"labels": order, "values": counts.astype(int).tolist()}

    def _hourly(self, df):
        counts = df.groupby("hour").size().reindex(range(24), fill_value=0)
        return {"labels": [str(i) for i in range(24)], "values": counts.astype(int).tolist()}

    def _hotspot_ranking(self, df):
        grouped = df.groupby("area_name").agg(
            cases=("crime_type", "size"),
            critical=("crime_severity", lambda s: int((s == "Critical").sum())),
            solved=("crime_solved_flag", "mean"),
        ).reset_index()
        grouped["risk_score"] = (grouped["cases"] / grouped["cases"].max() * 65) + (grouped["critical"] / grouped["critical"].max() * 35)
        grouped = grouped.sort_values("risk_score", ascending=False).head(10)
        return {
            "labels": grouped["area_name"].tolist(),
            "values": grouped["risk_score"].round(2).tolist(),
        }
