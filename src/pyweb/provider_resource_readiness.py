"""Readiness checks for initialized application resource graphs."""
import asyncio
import math
from collections.abc import Mapping
from dataclasses import dataclass
from inspect import isawaitable, iscoroutinefunction
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from .provider_resource_graph import resource_graph, resource_order


@dataclass(frozen=True)
class ResourceCheck:
    callback: object
    timeout: float = 2.0
    critical: bool = True

    def __post_init__(self):
        if (not callable(self.callback) or type(self.timeout) not in (int,float)
                or not math.isfinite(self.timeout) or not 0 < self.timeout <= 60
                or type(self.critical) is not bool):
            raise ValueError("Invalid resource check")


class ResourceReadiness:
    def __init__(self, specs, checks, *, attribute="pyweb_resource_graph"):
        self.specs = resource_graph(specs)
        self.order = resource_order(self.specs)
        if (not isinstance(checks, Mapping) or not checks.keys() <= self.specs.keys()
                or any(not isinstance(v, ResourceCheck) for v in checks.values())):
            raise ValueError("Invalid resource checks")
        if not isinstance(attribute,str) or not attribute.isidentifier() or attribute.startswith("_"):
            raise ValueError("Invalid resource state attribute")
        self.checks = dict(checks)
        self.attribute = attribute

    async def _probe(self, check, value):
        async with asyncio.timeout(check.timeout):
            if iscoroutinefunction(check.callback):
                result = await check.callback(value)
            else:
                result = await run_in_threadpool(check.callback, value)
                if isawaitable(result):
                    result = await result
            return result is True

    async def report(self, app):
        values = getattr(app.state, self.attribute, None)
        values = values if isinstance(values, Mapping) else {}
        result = {}
        for name in self.order:
            spec = self.specs[name]
            check = self.checks.get(name)
            critical = check.critical if check is not None else True
            if name not in values:
                status = "missing"
            elif spec["kind"] is not None and not isinstance(values[name], spec["kind"]):
                status = "invalid"
            elif any(result[parent]["status"] != "ready" for parent in spec["depends"]):
                status = "dependency_unavailable"
            elif check is None:
                status = "ready"
            else:
                try:
                    status = "ready" if await self._probe(check, values[name]) else "unready"
                except TimeoutError:
                    status = "timeout"
                except Exception:
                    status = "error"
            result[name] = {"status": status, "critical": critical}
        ready = all(row["status"] == "ready" for row in result.values() if row["critical"])
        return {"ready": ready, "resources": result}

    async def response(self, app, *, details=False):
        if type(details) is not bool:
            raise ValueError("Invalid details flag")
        report = await self.report(app)
        return JSONResponse(report if details else {"ready": report["ready"]},
                            status_code=200 if report["ready"] else 503,
                            headers={"Cache-Control":"no-store"})

    async def require(self, app):
        report = await self.report(app)
        if not report["ready"]:
            raise RuntimeError("Required application resources unavailable")
        return report
