"""Compare completed watcher windows and evaluate configured Pulse thresholds."""
from dataclasses import dataclass
from math import isfinite
import time

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select, case, and_, or_
from .watchers import WatcherEntry
from .watcher_hooks import ACTIONS, muted
from .pulse_watcher_metrics import _kinds, _metrics, _row
from .orm_tools import sync_call

_METRICS = ("observations", "operations", "error_observations", "slow_observations",
            "mean_ms", "max_ms", "error_rate", "slow_rate")
_PRIVATE = {"Cache-Control": "private, no-store"}


@dataclass(frozen=True)
class Threshold:
    kind: str
    action: str
    metric: str
    limit: float
    minimum_observations: int = 1

    def __post_init__(self):
        if (self.action not in ACTIONS.get(self.kind, ()) or self.metric not in _METRICS
                or type(self.limit) not in (int, float) or not isfinite(self.limit)
                or self.limit < 0 or self.metric.endswith("_rate") and self.limit > 1
                or type(self.minimum_observations) is not int or not 1 <= self.minimum_observations <= 1000000):
            raise ValueError("Invalid watcher threshold")


def _rates(row):
    count = row["observations"]
    return {**row, "error_rate": row["error_observations"]/count if count else None,
            "slow_rate": row["slow_observations"]/count if count else None}


def _delta(current, previous):
    return {metric: current[metric]-previous[metric]
            if current[metric] is not None and previous[metric] is not None
            and (metric not in ("mean_ms", "max_ms") or current["observations"] and previous["observations"])
            else None for metric in _METRICS}


class PulseComparison:
    """Only captured watcher observations, never extrapolated total traffic."""

    def __init__(self, db, thresholds=()):
        if not isinstance(thresholds, (tuple, list)) or len(thresholds) > 100 or any(
                not isinstance(rule, Threshold) for rule in thresholds):
            raise ValueError("Invalid threshold inventory")
        keys = [(r.kind, r.action, r.metric) for r in thresholds]
        if len(set(keys)) != len(keys):
            raise ValueError("Duplicate threshold")
        self.db = db
        self.thresholds = tuple(thresholds)

    def compare(self, *, minutes=60, kinds=None, now=None):
        kinds = _kinds(kinds)
        now = int(time.time()) if now is None else now
        if type(minutes) is not int or not 1 <= minutes <= 10080 or type(now) is not int or not 0 <= now <= 2**62:
            raise ValueError("Invalid comparison window")
        end = now//60*60
        start = end-minutes*60
        before = start-minutes*60
        if before < 0:
            raise ValueError("Insufficient timestamp history")
        e = WatcherEntry
        pairs = or_(*(and_(e.kind == kind, e.action.in_(ACTIONS[kind])) for kind in kinds))
        period = case((e.recorded >= start, 1), else_=0)
        stmt = select(period, e.kind, e.action, *_metrics()).where(
            e.recorded >= before, e.recorded < end, pairs,
        ).group_by(period, e.kind, e.action)
        with muted(), self.db.transaction() as session:
            rows = session.execute(stmt).all()
        values = {(int(p), k, a): _rates(_row(row)) for p, k, a, *row in rows}
        empty = _rates(_row((0, 0, 0, 0, 0, 0)))
        comparisons = []
        for kind in kinds:
            for action in ACTIONS[kind]:
                current = values.get((1, kind, action), empty)
                previous = values.get((0, kind, action), empty)
                comparisons.append({"kind": kind, "action": action,
                    "current": dict(current), "previous": dict(previous),
                    "delta": _delta(current, previous)})
        lookup = {(row["kind"], row["action"]): row["current"] for row in comparisons}
        alerts = []
        for rule in self.thresholds:
            if (rule.kind, rule.action) not in lookup:
                continue
            row = lookup[(rule.kind, rule.action)]
            value = row[rule.metric]
            enough = row["observations"] >= rule.minimum_observations
            alerts.append({"kind": rule.kind, "action": rule.action, "metric": rule.metric,
                           "limit": rule.limit, "value": value, "observations": row["observations"],
                           "state": "insufficient-data" if not enough or value is None
                           else "breached" if value >= rule.limit else "normal"})
        return {"current": {"start": start, "end": end},
                "previous": {"start": before, "end": start},
                "basis": "captured_watcher_observations",
                "comparisons": comparisons, "thresholds": alerts}

    def router(self, current_user, authorize):
        if not callable(current_user) or not callable(authorize):
            raise TypeError("Explicit metrics policy required")
        router = APIRouter(prefix="/pulse")
        @router.get("/watcher-comparison")
        def report(response: Response, minutes: int = Query(60, ge=1, le=10080),
                   kind: list[str] | None = Query(None), user=Depends(current_user)):
            if user is None or sync_call(authorize, user, "watcher-comparison") is not True:
                raise HTTPException(403, "Denied", headers=_PRIVATE)
            try:
                result = self.compare(minutes=minutes, kinds=kind)
            except ValueError:
                raise HTTPException(422, "Invalid metrics selection", headers=_PRIVATE) from None
            response.headers.update(_PRIVATE)
            return result
        return router
