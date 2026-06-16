# Crime Intelligence and Prediction Platform

A portfolio-grade MCA major project implementing an enterprise-style crime analytics dashboard with synthetic large-scale crime data, machine learning model comparison, hotspot analysis, and a premium dark glassmorphism UI.

## Features

- 100,000+ generated crime records with realistic correlations
- Flask Blueprints with modular API, service, model, and database layers
- SQLite persistence using SQLAlchemy
- XGBoost, Random Forest, and Decision Tree training and comparison
- Saved model artifacts with automatic loading on later runs
- KPI cards, trend cards, dynamic tables, heatmaps, risk indicators, and prediction panel
- Interactive Chart.js dashboards
- Hotspot detection using area-level geographic grouping, clustering, and risk scoring
- Input validation, structured API responses, logging, and error handling
- Responsive dark enterprise UI inspired by modern analytics platforms

## Run

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

The first launch generates the synthetic dataset, creates the SQLite database, trains all models, saves artifacts, and then starts the app. Later launches load the saved dataset and models automatically.

## Project Structure

```text
crime_platform/
  api/                  REST API routes
  models/               SQLAlchemy and ML metadata models
  services/             Data, analytics, hotspot, and ML services
  utils/                Validation, responses, logging, exceptions
  web/                  Web blueprint
  templates/            Jinja templates
  static/               CSS and JavaScript assets
data/                   Generated dataset and SQLite database
artifacts/              Saved ML models, metrics, and encoders
logs/                   Application logs
```
