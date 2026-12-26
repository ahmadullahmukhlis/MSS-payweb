"""Typed cross-field and indexed-row validation for JSON composite forms."""
from dataclasses import dataclass
from copy import deepcopy
from .form_json_detailed import DetailedJsonCompositeForm
from .form_typed_fields import _MISSING
from .orm_tools import sync_call
from .validation import ValidationError

@dataclass(frozen=True)
class FieldConstraint:
    """Callback receives isolated field value, containing row/root and root data.

    It must return the literal boolean True to accept. Missing values are
    skipped unless check_missing=True; then the callback receives None.
    The message is trusted application text and never built from input.
    """
    path:str
    check:object
    message:str
    check_missing:bool=False

def _value(data,parts):
    for part in parts:
        if not isinstance(data,dict) or part not in data:return _MISSING
        data=data[part]
    return data

class RuleJsonForm(DetailedJsonCompositeForm):
    """Apply declared field rules only after typed decoding succeeds.

    Wildcard paths select one declared repeater row (items.*.price).
    No unknown keys or raw input values are reflected in error messages.
    """
    def __init__(self,contract,constraints,*,max_errors=100,max_checks=10000):
        super().__init__(contract,max_errors=max_errors)
        if not isinstance(constraints,(list,tuple)) or not 1<=len(constraints)<=100:
            raise ValueError("Invalid constraint inventory")
        if type(max_checks) is not int or not 1<=max_checks<=100000:raise ValueError("Invalid check budget")
        self.max_checks=max_checks
        self._constraints=tuple(self._compile(rule) for rule in constraints)

    def _compile(self,rule):
        if not isinstance(rule,FieldConstraint) or not isinstance(rule.path,str) or not callable(rule.check) or not isinstance(rule.message,str) or not 1<=len(rule.message)<=512 or type(rule.check_missing) is not bool:
            raise ValueError("Invalid field constraint")
        parts=tuple(rule.path.split("."))
        if len(parts)>=3 and parts[1]=="*":
            group=self.contract.repeaters.get(parts[0])
            field=".".join(parts[2:])
            if group is None or field not in group.paths:raise ValueError("Unknown repeater constraint path")
            return rule,parts[0],tuple(group.paths[field])
        if self.contract.normal is None or rule.path not in self.contract.normal.paths:
            raise ValueError("Unknown form constraint path")
        return rule,None,tuple(self.contract.normal.paths[rule.path])

    def constraint_catalog(self):
        return tuple({"path":r.path,"message":r.message,"check_missing":r.check_missing} for r,_,_ in self._constraints)

    def _targets(self,data):
        for rule,group,parts in self._constraints:
            if group is None:yield rule,rule.path,_value(data,parts),data
            else:
                for i,row in enumerate(data[group]):
                    yield rule,f"{group}.{i}."+".".join(parts),_value(row,parts),row

    def decode(self,value):
        data=super().decode(value)
        count=sum(1 if group is None else len(data[group]) for _,group,_ in self._constraints)
        if count>self.max_checks:raise ValidationError({"_payload":["Form rule budget exceeded."]})
        errors={}
        for rule,path,field,context in self._targets(data):
            if field is _MISSING and not rule.check_missing:continue
            if sync_call(rule.check,None if field is _MISSING else deepcopy(field),deepcopy(context),deepcopy(data)) is not True:
                if path not in errors:
                    if len(errors)>=self.max_errors:break
                    errors[path]=[]
                if rule.message not in errors[path] and len(errors[path])<10:errors[path].append(rule.message)
        if errors:raise ValidationError(errors)
        return data

    def batch_result(self,values,*,actor,authorize,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(values,(list,tuple)) or not 1<=len(values)<=maximum:
            raise ValueError("Invalid form batch")
        if actor is None or not callable(authorize):raise PermissionError("Form batch denied")
        from .http_json_body_strict import validate_decoded_json
        for value in values:validate_decoded_json(value,max_depth=32,max_nodes=10000)
        rows=deepcopy(tuple(values))
        for i,row in enumerate(rows):
            if sync_call(authorize,actor,i,deepcopy(row)) is not True:raise PermissionError("Form batch denied")
        results=tuple(self.result(row) for row in rows)
        return {"valid":all(r["valid"] for r in results),"rows":results,
                "accepted":sum(r["valid"] for r in results),"rejected":sum(not r["valid"] for r in results)}

    def require_batch(self,values,**options):
        report=self.batch_result(values,**options)
        if not report["valid"]:
            errors={}
            for i,row in enumerate(report["rows"]):
                for name,messages in row["errors"].items():
                    if len(errors)>=self.max_errors:break
                    errors[f"{i}.{name}"]=messages
            raise ValidationError(errors)
        return tuple(r["data"] for r in report["rows"])


    async def batch_result_async(self,values,*,actor,authorize,maximum=100):
        """Authorize all isolated submissions before executing form rules."""
        from inspect import isawaitable,iscoroutinefunction
        from starlette.concurrency import run_in_threadpool
        from .http_json_body_strict import validate_decoded_json
        if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(values,(list,tuple)) or not 1<=len(values)<=maximum:
            raise ValueError("Invalid form batch")
        if actor is None or not callable(authorize):raise PermissionError("Form batch denied")
        for value in values:validate_decoded_json(value,max_depth=32,max_nodes=10000)
        rows=deepcopy(tuple(values))
        for index,row in enumerate(rows):
            if iscoroutinefunction(authorize):
                decision=await authorize(actor,index,deepcopy(row))
            else:
                decision=await run_in_threadpool(authorize,actor,index,deepcopy(row))
                if isawaitable(decision):decision=await decision
            if decision is not True:raise PermissionError("Form batch denied")
        results=[]
        for row in rows:
            results.append(await run_in_threadpool(self.result,row))
        accepted=sum(result["valid"] for result in results)
        return {"valid":accepted==len(rows),"rows":tuple(results),
                "accepted":accepted,"rejected":len(rows)-accepted}
