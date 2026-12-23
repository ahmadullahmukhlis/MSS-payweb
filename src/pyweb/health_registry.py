"""Named readiness checks with sanitized public results and explicit criticality."""
import re
from threading import RLock
from inspect import iscoroutinefunction

def _name(name):
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}',name):
        raise ValueError('Invalid health check name')
    return name

class HealthChecks:
    def __init__(self):
        self._checks={}
        self._lock=RLock()

    def register(self,name,callback,*,critical=True):
        name=_name(name)
        if not callable(callback) or iscoroutinefunction(callback) or type(critical) is not bool:
            raise TypeError('Expected synchronous health check')
        with self._lock:
            if name in self._checks or len(self._checks)>=100: raise ValueError('Duplicate or excessive health checks')
            self._checks[name]=(callback,critical)
        return self

    def has(self,name):
        with self._lock: return _name(name) in self._checks

    def names(self):
        with self._lock: return tuple(self._checks)

    def forget(self,name):
        with self._lock: return self._checks.pop(_name(name),None) is not None

    def catalog(self):
        with self._lock: return {name:{'critical':critical} for name,(_,critical) in self._checks.items()}

    def run(self,names=None):
        from .orm_tools import sync_call
        with self._lock:
            if names is None: names=self.names()
            if not isinstance(names,(list,tuple)) or len(names)>100 or len(set(names))!=len(names):
                raise ValueError('Invalid health selection')
            selected=tuple((_name(name),self._checks[name]) for name in names)
        report={}
        for name,(callback,critical) in selected:
            try: ok=sync_call(callback) is True
            except Exception: ok=False
            report[name]={'ok':ok,'critical':critical}
        return report

    def ready(self):
        report=self.run()
        return all(row['ok'] for row in report.values() if row['critical'])

    def response(self,*,detailed=False):
        from starlette.responses import JSONResponse
        if type(detailed) is not bool: raise TypeError('Invalid detail policy')
        report=self.run()
        ok=all(row['ok'] for row in report.values() if row['critical'])
        data={'status':'ok' if ok else 'unavailable'}
        if detailed: data['checks']={name:row for name,row in report.items()}
        return JSONResponse(data,status_code=200 if ok else 503,headers={'Cache-Control':'no-store'})

    def router(self,*,prefix='/health',detailed=False):
        from fastapi import APIRouter
        from starlette.responses import JSONResponse
        if not isinstance(prefix,str) or not re.fullmatch(r'(?:/[A-Za-z0-9_-]+)+',prefix) or type(detailed) is not bool:
            raise ValueError('Invalid health route configuration')
        router=APIRouter(prefix=prefix)
        @router.get('/live',include_in_schema=False)
        def live(): return JSONResponse({'status':'ok'},headers={'Cache-Control':'no-store'})
        @router.get('/ready',include_in_schema=False)
        def ready(): return self.response(detailed=detailed)
        return router

    def clear(self):
        with self._lock:
            count=len(self._checks)
            self._checks.clear()
            return count

    def register_many(self,checks):
        if not isinstance(checks,dict) or not 1<=len(checks)<=100: raise ValueError('Invalid checks')
        for name,callback in checks.items():
            _name(name)
            if not callable(callback) or iscoroutinefunction(callback): raise TypeError('Expected synchronous check')
        with self._lock:
            if set(checks)&self._checks.keys() or len(self._checks)+len(checks)>100: raise ValueError('Duplicate or excessive checks')
            self._checks.update({name:(fn,True) for name,fn in checks.items()})
        return self

    def replace(self,name,callback,*,critical=True):
        name=_name(name)
        if not callable(callback) or iscoroutinefunction(callback) or type(critical) is not bool: raise TypeError('Invalid check')
        with self._lock:
            if name not in self._checks: raise KeyError(name)
            self._checks[name]=(callback,critical)
        return self

    def set_critical(self,name,critical):
        if type(critical) is not bool: raise TypeError('Expected boolean')
        with self._lock:
            callback,_=self._checks[_name(name)]
            self._checks[name]=(callback,critical)
        return self

    def critical_names(self):
        return tuple(name for name,row in self.catalog().items() if row['critical'])

    def optional_names(self):
        return tuple(name for name,row in self.catalog().items() if not row['critical'])

    def forget_many(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100: raise ValueError('Invalid selection')
        names=tuple(map(_name,names))
        with self._lock: return sum(self.forget(name) for name in dict.fromkeys(names))

    def failed_names(self,names=None):
        return tuple(name for name,row in self.run(names).items() if not row['ok'])

    def summary(self,names=None):
        report=self.run(names)
        return {'total':len(report),'passing':sum(r['ok'] for r in report.values()),'critical_failures':sum(not r['ok'] and r['critical'] for r in report.values()),'optional_failures':sum(not r['ok'] and not r['critical'] for r in report.values())}

    def check(self,name):
        return self.run([name])[name]['ok']

    def selected_response(self,names,*,detailed=False):
        from starlette.responses import JSONResponse
        if type(detailed) is not bool: raise TypeError('Invalid detail policy')
        report=self.run(names);ok=all(row['ok'] for row in report.values() if row['critical'])
        return JSONResponse({'status':'ok' if ok else 'unavailable',**({'checks':report} if detailed else {})},status_code=200 if ok else 503,headers={'Cache-Control':'no-store'})

    def register_optional(self,name,callback):
        return self.register(name,callback,critical=False)

    def register_specs(self,specs):
        if not isinstance(specs,dict) or not 1<=len(specs)<=100:
            raise ValueError("Invalid health specifications")
        for name,spec in specs.items():
            _name(name)
            if not isinstance(spec,(tuple,list)) or len(spec)!=2 or not callable(spec[0]) or iscoroutinefunction(spec[0]) or type(spec[1]) is not bool:
                raise ValueError("Invalid health specification")
        with self._lock:
            if set(specs)&self._checks.keys() or len(self._checks)+len(specs)>100:
                raise ValueError("Duplicate or excessive checks")
            self._checks.update({name:tuple(spec) for name,spec in specs.items()})
        return self

    def missing_names(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100:
            raise ValueError("Invalid check selection")
        with self._lock:
            return tuple(n for n in dict.fromkeys(map(_name,names)) if n not in self._checks)

    def require_names(self,names):
        if self.missing_names(names):
            raise LookupError("Missing health checks")
        return tuple(names)

    def names_under(self,prefix):
        if not isinstance(prefix,str) or not prefix:
            raise ValueError("Invalid prefix")
        return tuple(n for n in self.names() if n.startswith(prefix))

    def ready_for(self,names):
        if not names:
            raise ValueError("Empty check selection")
        return all(row["ok"] for row in self.run(names).values() if row["critical"])

    def all_healthy(self):
        return all(row["ok"] for row in self.run().values())

    def passing_names(self,names=None):
        return tuple(n for n,row in self.run(names).items() if row["ok"])

    def critical_failures(self):
        return tuple(n for n,row in self.run().items() if row["critical"] and not row["ok"])

    def clone(self):
        result=HealthChecks()
        with self._lock:
            result._checks=dict(self._checks)
        return result
