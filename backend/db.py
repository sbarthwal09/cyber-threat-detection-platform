"""SQLite models and persistence shared by uploads and replay."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import DateTime, Float, ForeignKey, String, create_engine, event, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from ml.data import CATEGORIES

SEVERITY = {"Probe": "Low", "DoS": "Medium", "R2L": "High", "U2R": "High"}
LEVELS = ["Low", "Medium", "High"]


class Base(DeclarativeBase):
    """Base class for the two persisted tables."""


class Prediction(Base):
    """Store one model decision for one submitted or replayed row."""

    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    source: Mapped[str] = mapped_column(String(8))
    prediction: Mapped[str] = mapped_column(String(6))
    category: Mapped[str] = mapped_column(String(6))
    confidence: Mapped[float] = mapped_column(Float)
    attack_score: Mapped[float] = mapped_column(Float)
    category_score: Mapped[float] = mapped_column(Float)


class Alert(Base):
    """Store at most one alert per attack decision."""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    prediction_id: Mapped[int] = mapped_column(ForeignKey("predictions.id"), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    severity: Mapped[str] = mapped_column(String(6))


def open_db(url: str, root: Path):
    """Resolve local database paths consistently and enforce the one-to-one link."""
    parsed = make_url(url)
    if not parsed.drivername.startswith("sqlite") or not parsed.database or parsed.database == ":memory:":
        raise ValueError("DATABASE_URL must identify a SQLite database file.")
    path = root / parsed.database
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(parsed.set(database=str(path)), connect_args={"timeout": 10})

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _connection_record):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    return engine, sessionmaker(engine, expire_on_commit=False)


def stored_utc(value: datetime) -> datetime:
    """Use naive UTC consistently because SQLite does not keep timezone offsets."""
    return value.astimezone(UTC).replace(tzinfo=None)


def as_iso(value: datetime) -> str:
    """Expose stored UTC timestamps unambiguously to browsers."""
    return value.isoformat() + "Z"


def save_predictions(sessions, rows: list[dict], source: str) -> list[dict]:
    """Commit the predictions and their alerts together, or roll back the whole batch."""
    now = stored_utc(datetime.now(UTC))
    with sessions.begin() as db:
        predictions = [Prediction(created_at=now, source=source, **row) for row in rows]
        db.add_all(predictions)
        db.flush()
        db.add_all([
            Alert(prediction_id=item.id, created_at=now, severity=SEVERITY[item.category])
            for item in predictions if item.prediction == "Attack"
        ])
    return [dict(row, id=item.id, created_at=as_iso(now)) for row, item in zip(rows, predictions)]


def dashboard_stats(db: Session) -> dict:
    """Read counts from SQLite and include zero totals for categories not seen yet."""
    by_label = dict(db.execute(
        select(Prediction.prediction, func.count()).group_by(Prediction.prediction)
    ).all())
    by_type = dict(db.execute(
        select(Prediction.category, func.count())
        .where(Prediction.prediction == "Attack")
        .group_by(Prediction.category)
    ).all())
    by_severity = dict(db.execute(
        select(Alert.severity, func.count()).group_by(Alert.severity)
    ).all())

    minute = func.strftime("%Y-%m-%dT%H:%M:00Z", Alert.created_at)
    last = stored_utc(datetime.now(UTC)).replace(second=0, microsecond=0)
    first = last - timedelta(minutes=9)
    counts = dict(db.execute(
        select(minute, func.count()).where(Alert.created_at >= first).group_by(minute)
    ).all())
    timeline = [
        (first + timedelta(minutes=offset)).isoformat(timespec="seconds") + "Z"
        for offset in range(10)
    ]
    return {
        "total": sum(by_label.values()),
        "normal": by_label.get("Normal", 0),
        "attacks": by_label.get("Attack", 0),
        "attack_categories": {category: by_type.get(category, 0) for category in CATEGORIES[1:]},
        "severity": {level: by_severity.get(level, 0) for level in LEVELS},
        "alerts_over_time": [{"minute": stamp, "count": counts.get(stamp, 0)} for stamp in timeline],
    }


def list_alerts(db: Session, severity, category, since, until, limit: int) -> list[dict]:
    """Apply optional filters before taking the latest matching alerts."""
    query = select(Alert, Prediction).join(Prediction)
    if severity:
        query = query.where(Alert.severity == severity)
    if category:
        query = query.where(Prediction.category == category)
    if since:
        query = query.where(Alert.created_at >= stored_utc(since))
    if until:
        query = query.where(Alert.created_at <= stored_utc(until))
    rows = db.execute(query.order_by(Alert.created_at.desc(), Alert.id.desc()).limit(limit))
    return [
        {
            "id": alert.id, "prediction_id": item.id, "created_at": as_iso(alert.created_at),
            "severity": alert.severity, "category": item.category, "source": item.source,
            "confidence": item.confidence,
        }
        for alert, item in rows
    ]
