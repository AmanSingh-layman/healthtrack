from datetime import datetime, timedelta, timezone

from app.database import Base, SessionLocal, engine
from app.models import SymptomLog


def seed_sample_data() -> None:
    """Populate realistic sample symptom logs across the last 30 days for demo use."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        existing = (
            db.query(SymptomLog)
            .filter(SymptomLog.patient_id == "patient_001")
            .count()
        )
        if existing > 0:
            print(f"Database already has {existing} logs for patient_001. Skipping seed.")
            return

        now = datetime.now(timezone.utc)
        sample_logs = [
            ("patient_001", "Mild morning headache and eye strain", 3, now - timedelta(days=24, hours=4)),
            ("patient_001", "Persistent tension headache after work", 5, now - timedelta(days=19, hours=2)),
            ("patient_001", "Moderate migraine with light sensitivity", 7, now - timedelta(days=14, hours=6)),
            ("patient_001", "Fatigue and mild dizziness in the afternoon", 4, now - timedelta(days=10, hours=3)),
            ("patient_001", "Sharp migraine and nausea", 8, now - timedelta(days=6, hours=5)),
            ("patient_001", "Dull headache improving after rest", 4, now - timedelta(days=3, hours=1)),
            ("patient_001", "Slight neck stiffness, no headache", 2, now - timedelta(days=1, hours=2)),
        ]

        for patient_id, desc, severity, ts in sample_logs:
            db.add(
                SymptomLog(
                    patient_id=patient_id,
                    symptom_description=desc,
                    severity=severity,
                    timestamp=ts,
                )
            )
        db.commit()
        print(f"Seeded {len(sample_logs)} sample symptom logs for patient_001.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_sample_data()