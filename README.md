# HealthTrack — Patient Symptom Tracker

HealthTrack is a lightweight full-stack web application that enables patients to log and track their symptoms over time while providing healthcare providers with chronological logs and 30-day average severity trend visualizations.

---

## Features & Requirement Coverage

- **Symptom Data Model (Must):** SQLite + SQLAlchemy ORM model (`SymptomLog`) storing `patient_id`, `symptom_description`, `severity` (1–10 with a database-level `CHECK` constraint), and timezone-aware UTC `timestamp`, indexed on `(patient_id, timestamp)`.
- **Validated Submission API (Must):** `POST /api/symptoms` validates non-empty/non-whitespace descriptions and patient IDs, enforces strict integer severity (`1–10`, rejecting floats, booleans, strings, and out-of-range values), and returns structured `201 Created` or `422 Unprocessable Entity` responses.
- **Chronological Retrieval API (Must):** `GET /api/symptoms/{patient_id}` returns all logs for a specific patient sorted strictly in **ascending** order by timestamp.
- **Patient Front-End & Table (Should):** Responsive single-page interface (`static/index.html`) allowing patients to log symptoms and view their history in a chronological table with the **latest entries at the bottom**.
- **Front-End Error Handling (Should):** Catches both API validation/server errors (`4xx`/`5xx`) and network failures (e.g., server offline) and surfaces clear, dismissible feedback banners.
- **30-Day Severity Line Chart (Could):** `GET /api/symptoms/{patient_id}/trends` computes daily average severity over the last 30 days (UTC) and renders an interactive Chart.js line chart alongside 30-day entry count and overall average metrics.

---

## Tech Stack

- **Backend:** Python 3.11, FastAPI, SQLAlchemy 2.0, Pydantic v2, SQLite
- **Frontend:** HTML5, Vanilla JavaScript, Tailwind CSS (CDN), Chart.js (CDN)
- **Testing:** Pytest, FastAPI `TestClient` (HTTPX) with isolated in-memory SQLite

---

## Project Structure

```text
healthtrack/
├── app/
│   ├── __init__.py
│   ├── database.py      # SQLite engine & request-scoped DB session dependency
│   ├── models.py        # SymptomLog ORM model, CHECK constraint, composite index
│   ├── schemas.py       # Strict Pydantic v2 input/output validation schemas
│   ├── crud.py          # Ascending queries & 30-day daily average aggregation
│   └── main.py          # FastAPI routes, custom validation handler, static serving
├── static/
│   └── index.html       # Symptom entry form, chronological table, Chart.js trend chart
├── tests/
│   └── test_api.py      # 15 automated tests covering all requirements and edge cases
├── seed.py              # Populates 7 sample logs over the last 30 days for patient_001
├── pytest.ini           # Pytest pythonpath & test discovery config
├── requirements.txt
└── README.md