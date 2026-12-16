# MargSetu — Landslide & Highway Blockage Prediction for North-East India

**MargSetu predicts which mountain highway segments in India's North Eastern Region (NER) are likely to be blocked by landslides or floods, and re-routes emergency convoys around them before they get stuck.**

Built for Smart India Hackathon problem **SIH26002**, Ministry of Development of North Eastern Region (MDoNER).

![MargSetu control room: hazard-scored NH10 segments between Siliguri and Gangtok, with the Segment Alpha-7 risk panel open](docs/images/dashboard-overview.png)

---

## The problem

Every monsoon, landslides and cloudbursts cut highways such as NH10 (Siliguri–Gangtok). Standard GPS navigation keeps sending relief trucks onto roads that are already blocked or about to fail. Convoys carrying medicine, food and fuel get stranded for days.

## What MargSetu does

1. **Scores every road segment for hazard.** A CPU-only XGBoost model combines terrain (slope, aspect, curvature, Topographic Wetness Index, distance to fault lines) with a 7-day decay-weighted Antecedent Rainfall Index.
2. **Explains each score in plain English.** SHAP values give the top 3 drivers, for example "+42% soil saturation, +28% slope above 30°".
3. **Re-routes around danger.** Edge costs in the road graph grow with hazard probability. Segments at `CRITICAL_AVOID` are removed from routing.
4. **Works offline in the field.** Drivers file hazard reports with no signal. Reports sync when the connection returns, and a dispatcher verifies them with one click.

| Risk level | Hazard score | Routing behaviour |
|---|---|---|
| `SAFE` | < 0.35 | Normal cost |
| `WARNING_SLOW` | 0.35 – 0.70 | Cost penalty, reduced speed |
| `CRITICAL_AVOID` | ≥ 0.70 | Segment avoided |

![3D terrain mode with the field report panel and a verified landslide photo](docs/images/terrain-3d.png)

---

## Architecture

```
 SRTM 30 m DEM + IMD rainfall
            │
            ▼
 ┌──────────────────────────────┐
 │ ML pipeline (src/ml)         │  terrain features, ARI index,
 │ XGBoost + SHAP               │  hazard probability per segment
 └──────────────┬───────────────┘
                ▼
 ┌──────────────────────────────┐
 │ Routing backend (src/backend)│  edge-cost mutation, OSRM / pgRouting,
 │ FastAPI gateway              │  offline sync API, rate limiting
 └──────────────┬───────────────┘
                ▼
 ┌──────────────────────────────┐
 │ Control room + field app     │  MapLibre GL 3D dashboard (index.html),
 │                              │  React components, Flutter mobile app
 └──────────────────────────────┘
```

| Layer | Tech |
|---|---|
| ML | Python, XGBoost, scikit-learn, SHAP, pandas |
| Backend | FastAPI, Starlette middleware, PostGIS schema, OSRM |
| Dashboard | MapLibre GL JS 4.7, Tailwind CSS, OSRM + Nominatim |
| Mobile | Flutter (`mobile/`), offline sync manager |
| Hosting | Vercel serverless (`api/index.py`) |

---

## Quickstart

Requires Python 3.10+.

```bash
git clone https://github.com/Kkushak16/MargSetu.git
cd MargSetu
pip install -r requirements.txt xgboost pytest

# Run the dashboard and API
python -m uvicorn src.backend.app:app --port 8000
```

Open:

- `http://localhost:8000/` — control room dashboard
- `http://localhost:8000/docs` — interactive API docs

### Run the tests

```bash
python -m pytest -q        # or: python run_tests.py
```

All 33 tests pass, covering the ML pipeline, routing, offline sync, frontend assets and the SEO layer.

---

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | Control room dashboard (HTML) |
| `GET` | `/route-safe` | Hazard-aware route between two points (rate-limited, 60 req/min) |
| `POST` | `/ml/predict` | Hazard score for one segment |
| `POST` | `/ml/predict/batch` | Hazard scores for many segments |
| `POST` | `/api/v1/sync/up` | Upload offline field reports (idempotent) |
| `GET` | `/api/v1/sync/down` | Download updates since the last sync |
| `GET` | `/health` | Health check |
| `GET` | `/robots.txt`, `/sitemap.xml`, `/llms.txt` | Crawler and AI-engine discovery files |

---

## Model performance

The repository ships with a **1,000-segment synthetic dataset** (`data/landslide_training_set.csv`, 110 positives). Cross-validation uses GroupKFold by river basin, so every fold is tested on basins it never saw.

| Metric | Value |
|---|---|
| Mean PR-AUC | 0.71 |
| Recall at 90% precision | 35% |
| Strongest feature | 7-day rainfall index (`ari_7d`, 30% importance) |

These numbers come from `python -c "from src.ml.train import train_xgboost_hazard_model as t; t()"`. They measure the pipeline on synthetic data, not field accuracy. Validating on real NER landslide inventories is the next step. See [docs/model_card.md](docs/model_card.md) for design choices and limits.

---

## Search, AI-answer and accessibility readiness

The dashboard is a JavaScript map, so crawlers would otherwise see almost no text. `src/backend/seo.py` adds, at serve time:

- Title, description, canonical URL, Open Graph and Twitter card tags, built from the request host
- JSON-LD `SoftwareApplication` and `FAQPage` structured data
- A screen-reader and crawler readable summary with a 6-question FAQ
- `robots.txt` (AI answer-engine crawlers allowed), `sitemap.xml` and `llms.txt`

Lighthouse (desktop, local run):

| Category | Before | After |
|---|---|---|
| Accessibility | 80 | 100 |
| Best Practices | 96 | 96 |
| SEO | 100 | 100 |
| Agentic Browsing | 50 | 100 |

---

## Project structure

```
api/index.py              Vercel serverless entry point
index.html                Control room dashboard (served at /)
src/ml/                   DEM + rainfall pipelines, training, SHAP, predict API
src/backend/              FastAPI app, routing, sync, gateway, SEO layer, PostGIS schema
src/frontend/             React dashboard components, PWA sync manager, public assets
mobile/                   Flutter field app
models/                   Trained XGBoost model and metrics
data/                     Synthetic training set
docs/                     Model card, judge guide, README images
tests/                    Unit and integration tests
```

---

## Links

- Repository: <https://github.com/Kkushak16/MargSetu>
- Problem statement: SIH26002, Ministry of Development of North Eastern Region
