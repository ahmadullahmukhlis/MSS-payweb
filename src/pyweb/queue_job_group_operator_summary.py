import re

def group_summary(queue,group,*,authorize,actor,include_progress=False):
    if not isinstance(group,str) or not re.fullmatch("[a-f0-9]{32}",group) or not callable(authorize) or type(include_progress) is not bool:raise ValueError("Invalid group policy")
    if authorize(actor,group) is not True:return None
    result=queue.group_status(group)
    if result is None:return None
    summary={key:result[key] for key in ("id","total","counts","complete","has_failures","cancelled","finished")}
    summary["counts"]=dict(summary["counts"])
    if include_progress:
        total=summary["total"]
        counts=summary["counts"]
        if type(total) is not int or total<0 or any(type(v) is not int or v<0 for v in counts.values()) or sum(counts.values())!=total:raise ValueError("Inconsistent group inventory")
        finished=sum(counts.get(state,0) for state in ("done","failed","cancelled"))
        summary["progress"]={"terminal":finished,"remaining":total-finished,"basis_points":finished*10000//total if total else 0}
    return summary
