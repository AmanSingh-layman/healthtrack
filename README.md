@'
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
```

---

## Setup & Run Locally

### 1. Clone & Create Virtual Environment
```bash
git clone [https://github.com/AmanSingh-layman/healthtrack.git](https://github.com/AmanSingh-layman/healthtrack.git)
cd healthtrack
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Seed Sample Data (Optional)
Populate 7 realistic symptom logs across the last 30 days for `patient_001`:
```bash
python seed.py
```

### 4. Start the Application
```bash
uvicorn app.main:app --reload
```
- **Web App:** http://127.0.0.1:8000
- **Interactive API Docs (Swagger UI):** http://127.0.0.1:8000/docs

### 5. Run Automated Tests
```bash
pytest -v
```

---

## API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check (`{"status": "ok"}`) |
| `POST` | `/api/symptoms` | Create a validated symptom log (`201 Created` / `422 Unprocessable Entity`) |
| `GET` | `/api/symptoms/{patient_id}` | List all logs for a patient sorted ascending by `timestamp` |
| `GET` | `/api/symptoms/{patient_id}/trends` | Daily average severity over the last 30 days (UTC) |

---

## Key Technical Decisions

1. **FastAPI + SQLite + Zero-Build Frontend:** Chosen for instant local reproducibility with zero Node/Docker setup overhead, automatic OpenAPI docs, and strict request/response typing.
2. **Defense-in-Depth Validation:** Enforced severity bounds (`1–10`) at three layers—client-side form checks, Pydantic `StrictInt` + custom whitespace validators (blocking `True`/`False`, floats, and blank strings), and a SQLite `CheckConstraint`.
3. **UTC Timestamp Normalization & Composite Indexing:** All timestamps are normalized to UTC before storage and comparison, and indexed on `(patient_id, timestamp)` to keep chronological lookups fast and deterministic.
4. **Safe DOM Rendering:** The frontend constructs table cells using `textContent` instead of `innerHTML` to prevent XSS from arbitrary symptom descriptions.
5. **Isolated In-Memory Test Database:** `tests/test_api.py` overrides `get_db` with a fresh in-memory SQLite database (`StaticPool`) per test so `pytest` is fast, repeatable, and never mutates local data.

---

## AI Usage

- **Tool Used:** Google Gemini
- **Parts Touched:** Architecture planning, initial scaffolding for FastAPI routes, SQLAlchemy models, Pydantic schemas, Tailwind/Chart.js frontend layout, `pytest` test cases, and README drafting.
- **What I Verified and Changed:**
  - Configured the local Python `.venv`, linked and maintained incremental Git commits on GitHub, and ran the full app and API end-to-end locally.
  - Executed the `pytest` suite and diagnosed two real issues: (1) bare `pytest` import resolution (fixed by adding `pytest.ini` with `pythonpath = .`) and (2) a Pydantic v2 `TypeError: Object of type ValueError is not JSON serializable` triggered when custom `@field_validator` errors were returned by the custom exception handler (fixed in `app/main.py` using FastAPI's `jsonable_encoder`).
  - Manually verified all UI flows in the browser: pre-seeded 30-day trend chart rendering, bottom-anchored chronological table ordering, invalid input rejection, and offline/network failure error banner behavior.
'@ | Set-Content -Path README.md -Encoding utf8