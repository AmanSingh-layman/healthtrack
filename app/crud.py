from collections import defaultdict
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SymptomLog
from app.schemas import DailyTrendPoint, SymptomCreate, TrendResponse


def create_symptom_log(db: Session, payload: SymptomCreate) -> SymptomLog:
    """Persist a validated symptom log entry with a UTC timestamp."""
    entry_timestamp = payload.timestamp or datetime.now(timezone.utc)

    db_log = SymptomLog(
        patient_id=payload.patient_id,
        symptom_description=payload.symptom_description,
        severity=payload.severity,
        timestamp=entry_timestamp,
    )
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return db_log


def get_symptom_logs_by_patient(db: Session, patient_id: str) -> list[SymptomLog]:
    """Return all symptom logs for a patient sorted in ascending order by timestamp."""
    stmt = (
        select(SymptomLog)
        .where(SymptomLog.patient_id == patient_id.strip())
        .order_by(SymptomLog.timestamp.asc(), SymptomLog.id.asc())
    )
    return list(db.scalars(stmt).all())


def get_30_day_severity_trends(db: Session, patient_id: str) -> TrendResponse:
    """Calculate daily average symptom severity over the last 30 days (UTC)."""
    cleaned_id = patient_id.strip()
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)

    all_logs = get_symptom_logs_by_patient(db, cleaned_id)

    recent_logs: list[SymptomLog] = []
    for log in all_logs:
        ts = log.timestamp
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if ts >= cutoff:
            recent_logs.append(log)

    grouped: dict[str, list[int]] = defaultdict(list)
    for log in recent_logs:
        ts = log.timestamp
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        day_key = ts.strftime("%Y-%m-%d")
        grouped[day_key].append(log.severity)

    daily_trends = [
        DailyTrendPoint(
            date=day,
            average_severity=round(sum(scores) / len(scores), 2),
            entry_count=len(scores),
        )
        for day, scores in sorted(grouped.items())
    ]

    overall_avg = (
        round(sum(log.severity for log in recent_logs) / len(recent_logs), 2)
        if recent_logs
        else None
    )

    return TrendResponse(
        patient_id=cleaned_id,
        window_days=30,
        total_entries=len(recent_logs),
        overall_average_severity=overall_avg,
        daily_trends=daily_trends,
    )