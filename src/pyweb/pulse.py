"""Bounded historical aggregates over metadata-only request diagnostics."""
import time
from sqlalchemy import select, func, case
from .request_diagnostics import RequestEntry

class Pulse:
    def __init__(self, db):
        self.db = db

    def requests(self, *, minutes=60, limit=20, now=None, route=None, method=None, min_status=None, max_status=None, order_by='requests'):
        if type(minutes) is not int or not 1 <= minutes <= 10080 or type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Invalid analytics window")
        now = int(time.time()) if now is None else now
        if type(now) is not int or not 0<=now<=2**63-1:
            raise ValueError("Invalid clock")
        conditions = (RequestEntry.recorded >= now - minutes * 60, RequestEntry.recorded <= now)
        if route is not None:
            if not isinstance(route,str) or not route or len(route)>512:raise ValueError('Invalid route')
            conditions+=(RequestEntry.route==route,)
        if method is not None:
            if not isinstance(method,str) or method not in ('GET','HEAD','POST','PUT','PATCH','DELETE','OPTIONS','TRACE','CONNECT'):raise ValueError('Invalid method')
            conditions+=(RequestEntry.method==method,)
        for status in (min_status,max_status):
            if status is not None and (type(status) is not int or not 100<=status<=599):raise ValueError('Invalid status')
        if min_status is not None and max_status is not None and min_status>max_status:raise ValueError('Invalid status range')
        if min_status is not None:conditions+=(RequestEntry.status>=min_status,)
        if max_status is not None:conditions+=(RequestEntry.status<=max_status,)
        failures = func.sum(case((RequestEntry.status >= 500, 1), else_=0))
        metrics = (func.count(), failures, func.avg(RequestEntry.duration_ms),
                   func.max(RequestEntry.duration_ms), func.sum(RequestEntry.queries))
        def row(values):
            count, errors, avg, maximum, queries = values
            return {"requests": int(count), "server_errors": int(errors or 0),
                    "mean_ms": float(avg or 0), "max_ms": int(maximum or 0),
                    "queries": int(queries or 0)}
        ordering={'requests':metrics[0],'errors':metrics[1],'mean_ms':metrics[2],'max_ms':metrics[3],'queries':metrics[4]}
        if not isinstance(order_by,str) or order_by not in ordering:raise ValueError('Invalid analytics ordering')
        with self.db.transaction() as session:
            total = row(session.execute(select(*metrics).where(*conditions)).one())
            groups = session.execute(select(RequestEntry.route, RequestEntry.method, *metrics)
                .where(*conditions).group_by(RequestEntry.route, RequestEntry.method)
                .order_by(ordering[order_by].desc(), RequestEntry.route, RequestEntry.method).limit(limit)).all()
        return {"minutes": minutes, "total": total,
                "routes": [{"route": item[0], "method": item[1], **row(item[2:])} for item in groups]}

    def watcher_metrics(self, **options):
        """Aggregate captured diagnostic watcher observations."""
        from .pulse_watcher_metrics import WatcherMetrics
        return WatcherMetrics(self.db).report(**options)
