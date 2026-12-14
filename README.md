# MedPulse – HCP Medicine Intelligence

**MedPulse** is an AI-based NLP and Machine Learning platform designed to collect and analyze medicine-related information from medical articles and public discussions, identifying medicine **benefits**, **costs**, **side effects**, and **sentiments** inside an interactive dashboard.

## Architecture

- **NLP & ML Engine** (`backend/nlp_engine.py`):
  - `scikit-learn` TF-IDF (1–2 n-grams) + Calibrated Logistic Regression classifiers for **Sentiment** (`Positive`, `Neutral`, `Negative`) and **3 Intelligence Pillars** (`Benefits`, `Side Effects`, `Cost & Access`).
  - Domain-aware clinical phrase extraction & sentence-level evidence attribution.
  - Brand-to-generic medicine normalization (e.g., *Ozempic* → *Semaglutide*, *Eliquis* → *Apixaban*).
- **Data Collection & Persistence** (`backend/collector.py`, `backend/database.py`):
  - Pre-seeded multi-month corpus across 8 key therapies (Medical Articles + Public Discussions).
  - Live **NCBI PubMed E-utilities** collector (`POST /api/collect/pubmed`).
  - Webpage article/forum extractor (`POST /api/collect/url`) via `BeautifulSoup`.
  - SQLite persistence (`medpulse.db`).
- **Interactive Dashboard** (`frontend/`):
  - **Intelligence Overview**: KPIs, Medical Articles vs. Public Discussions sentiment trend chart, aspect prevalence divergence chart, top extracted signals, and clickable medicine comparison matrix.
  - **Medicine Deep-Dive**: Per-medicine profile, HCP vs. Public divergence analysis, extracted benefits/side-effects/cost tags, and analyzed evidence feed.
  - **Live NLP Analyzer & Collector**: Real-time text/discussion analyzer with ML probabilities & evidence highlighting, live PubMed collector, URL collector, and 5-fold cross-validation model diagnostics.
  - **Source Explorer**: Searchable, filterable feed of all analyzed documents.

## Quick Start

```bash
python run.py
```

Then open **http://127.0.0.1:8000** in your browser (Swagger API docs at **http://127.0.0.1:8000/docs**).

### Development Mode (Frontend Hot Reload)

```bash
# Terminal 1 (Backend)
python run.py

# Terminal 2 (Frontend)
cd frontend
npm run dev
```

## Running Tests

```bash
pytest -v
```
