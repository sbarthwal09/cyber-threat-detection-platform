"""Paginated alert views and export, using one filter definition."""

import csv
from io import StringIO
from typing import Literal, Self

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import AwareDatetime, BaseModel, Field, model_validator
from sqlalchemy import String, case, cast, func, or_, select
from starlette.responses import StreamingResponse

from backend.db import Alert, AlertContext, Prediction, alert_summary, filter_alerts

router = APIRouter(prefix="/api/alerts")
MAX_PAGE = 10_000
SEVERITY_REASON = {
    "Probe": "Reconnaissance is rated Low because it indicates probing rather than disruption or access.",
    "DoS": "Denial of service is rated Medium because it can disrupt service availability.",
    "R2L": "Remote-to-local is rated High because it suggests unauthorised local access.",
    "U2R": "User-to-root is rated High because it suggests a gain in administrative privileges.",
}


class AlertFilters(BaseModel):
    severity: Literal["Low", "Medium", "High"] | None = None
    category: Literal["DoS", "Probe", "R2L", "U2R"] | None = None
    since: AwareDatetime | None = None
    until: AwareDatetime | None = None
    q: str = Field(default="", max_length=100)
    sort: Literal["time", "severity", "category", "source", "confidence"] = "time"
    order: Literal["asc", "desc"] = "desc"

    @model_validator(mode="after")
    def valid_dates(self) -> Self:
        if self.since and self.until and self.since > self.until:
            raise ValueError("The start time must precede the end time.")
        return self


class AlertPage(AlertFilters):
    page: int = Field(default=1, ge=1, le=MAX_PAGE)
    size: int = Field(default=10, ge=1, le=100)


def matching_alerts(filters: AlertFilters, *, with_context: bool = False):
    """Search labels, displayed sources, IDs, and saved categorical input fields."""
    columns = (Alert, Prediction, AlertContext) if with_context else (Alert, Prediction)
    query = filter_alerts(
        select(*columns).join(Prediction, Alert.prediction_id == Prediction.id)
        .outerjoin(AlertContext, AlertContext.prediction_id == Prediction.id),
        filters.severity, filters.category, filters.since, filters.until,
    )
    term = filters.q.strip()
    if term:
        source = case((Prediction.source == "upload", "CSV upload"), else_="Replay")
        fields = [Alert.severity, Prediction.category, source, cast(Alert.id, String)]
        fields += [AlertContext.record[field].as_string() for field in ("protocol_type", "service", "flag")]
        query = query.where(or_(*(field.contains(term, autoescape=True) for field in fields)))
    return query


def sorted_alerts(query, filters: AlertFilters):
    severity_rank = case({"Low": 1, "Medium": 2, "High": 3}, value=Alert.severity)
    column = {
        "time": Alert.created_at, "severity": severity_rank, "category": Prediction.category,
        "source": Prediction.source, "confidence": Prediction.confidence,
    }[filters.sort]
    if filters.order == "asc":
        return query.order_by(column.asc(), Alert.id.asc())
    return query.order_by(column.desc(), Alert.id.desc())


@router.get("/page")
def alerts_page(request: Request, filters: AlertPage = Query()) -> dict:
    """Query a consistent count and one page, even while replay writes alerts."""
    query = matching_alerts(filters)
    with request.app.state.sessions() as db:
        db.connection().exec_driver_sql("BEGIN")
        total = db.scalar(select(func.count()).select_from(query.subquery()))
        page = min(filters.page, max(1, (total + filters.size - 1) // filters.size))
        rows = db.execute(
            sorted_alerts(query, filters).offset((page - 1) * filters.size).limit(filters.size)
        )
        items = [alert_summary(alert, item) for alert, item in rows]
    return {"items": items, "total": total, "page": page, "size": filters.size}


@router.get("/export.csv")
def export_alerts(request: Request, filters: AlertFilters = Query()):
    """Stream every matching alert in the current sort order, with its saved context."""
    query = sorted_alerts(matching_alerts(filters, with_context=True), filters)
    sessions = request.app.state.sessions

    def csv_rows():
        buffer = StringIO(newline="")
        writer = csv.writer(buffer)
        columns = [
            "id", "prediction_id", "created_at", "severity", "category", "source", "confidence",
            "attack_score", "category_score", "protocol_type", "service", "flag",
        ]
        writer.writerow(columns)
        yield buffer.getvalue()
        with sessions() as db:
            for alert, prediction, context in db.execute(query.execution_options(yield_per=200)):
                buffer.seek(0)
                buffer.truncate()
                record = context.record if context else {}
                item = alert_summary(alert, prediction) | {
                    "attack_score": prediction.attack_score,
                    "category_score": prediction.category_score,
                    "protocol_type": record.get("protocol_type", ""),
                    "service": record.get("service", ""),
                    "flag": record.get("flag", ""),
                }
                writer.writerow(item[column] for column in columns)
                yield buffer.getvalue()

    return StreamingResponse(
        csv_rows(), media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="filtered-alerts.csv"'},
    )


@router.get("/{alert_id}")
def alert_detail(request: Request, alert_id: int) -> dict:
    """Fetch recorded context when available, including saved class probabilities."""
    query = (
        select(Alert, Prediction, AlertContext).join(Prediction, Alert.prediction_id == Prediction.id)
        .outerjoin(AlertContext, AlertContext.prediction_id == Prediction.id)
        .where(Alert.id == alert_id)
    )
    with request.app.state.sessions() as db:
        row = db.execute(query).one_or_none()
        if row is None:
            raise HTTPException(404, "That alert is no longer available.")
        alert, prediction, context = row
        return {
            **alert_summary(alert, prediction), "severity_reason": SEVERITY_REASON[prediction.category],
            "category_score": prediction.category_score,
            "record": context.record if context else None,
            "probabilities": context.probabilities if context else None,
        }
