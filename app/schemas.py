from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator


class SymptomCreate(BaseModel):
    patient_id: str = Field(..., max_length=64, description="Unique patient identifier")
    symptom_description: str = Field(..., max_length=500, description="Non-empty symptom description")
    severity: StrictInt = Field(..., ge=1, le=10, description="Severity rating strictly between 1 and 10")
    timestamp: Optional[datetime] = Field(
        default=None,
        description="Optional ISO-8601 timestamp; defaults to current UTC time if omitted",
    )

    @field_validator("patient_id")
    @classmethod
    def validate_patient_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Patient ID cannot be empty or whitespace.")
        return cleaned

    @field_validator("symptom_description")
    @classmethod
    def validate_symptom_description(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Symptom description cannot be empty or whitespace.")
        return cleaned

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp_utc(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class SymptomResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: str
    symptom_description: str
    severity: int
    timestamp: datetime

    @field_validator("timestamp", mode="before")
    @classmethod
    def ensure_utc(cls, value: datetime) -> datetime:
        if isinstance(value, datetime) and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class SymptomCreateResponse(BaseModel):
    message: str
    data: SymptomResponse


class DailyTrendPoint(BaseModel):
    date: str  # YYYY-MM-DD (UTC)
    average_severity: float
    entry_count: int


class TrendResponse(BaseModel):
    patient_id: str
    window_days: int = 30
    total_entries: int
    overall_average_severity: Optional[float]
    daily_trends: list[DailyTrendPoint]