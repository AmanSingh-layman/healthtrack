from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import crud
from app.database import Base, engine, get_db
from app.schemas import SymptomCreate, SymptomCreateResponse, SymptomResponse, TrendResponse

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="HealthTrack API",
    description="Patient symptom logging, chronological tracking, and 30-day severity trend analytics.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    """Return structured and human-readable validation errors for invalid inputs."""
    messages = []
    for err in exc.errors():
        field = ".".join(str(loc) for loc in err["loc"] if loc != "body")
        messages.append(f"{field}: {err['msg']}" if field else err["msg"])

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "message": "; ".join(messages),
            "detail": jsonable_encoder(exc.errors()),
        },
    )


@app.get("/api/health", tags=["Health"])
def health_check():
    return {"status": "ok"}


@app.post(
    "/api/symptoms",
    response_model=SymptomCreateResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Symptoms"],
)
def submit_symptom(payload: SymptomCreate, db: Session = Depends(get_db)):
    """Submit a new patient symptom log entry."""
    try:
        log = crud.create_symptom_log(db, payload)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save symptom log to the database.",
        ) from exc

    return SymptomCreateResponse(
        message="Symptom log recorded successfully.",
        data=SymptomResponse.model_validate(log),
    )


@app.get(
    "/api/symptoms/{patient_id}",
    response_model=list[SymptomResponse],
    tags=["Symptoms"],
)
def list_patient_symptoms(patient_id: str, db: Session = Depends(get_db)):
    """Retrieve all symptom logs for a specific patient, sorted ascending by timestamp."""
    if not patient_id.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Patient ID cannot be empty.",
        )
    return crud.get_symptom_logs_by_patient(db, patient_id)


@app.get(
    "/api/symptoms/{patient_id}/trends",
    response_model=TrendResponse,
    tags=["Analytics"],
)
def get_patient_trends(patient_id: str, db: Session = Depends(get_db)):
    """Retrieve daily average symptom severity over the last 30 days for a patient."""
    if not patient_id.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Patient ID cannot be empty.",
        )
    return crud.get_30_day_severity_trends(db, patient_id)


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend():
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"message": "Frontend not found. Visit /docs for the API."},
        )
    return FileResponse(index_path)