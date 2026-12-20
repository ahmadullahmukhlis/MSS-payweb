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

def validate_group_counts(summary):
    counts=summary["counts"];total=summary["total"]
    if type(total) is not int or total<0 or not isinstance(counts,dict) or any(not isinstance(k,str) or type(v) is not int or v<0 for k,v in counts.items()) or sum(counts.values())!=total:raise ValueError("Invalid group counts")
    return counts

def count_state(summary,state):
    return validate_group_counts(summary).get(state,0)

def failed_groups(summaries):
    return tuple(s["id"] for s in summaries if s["has_failures"] is True)

def incomplete_groups(summaries):
    return tuple(s["id"] for s in summaries if s["complete"] is not True)

def completed_fraction(summary):
    counts=validate_group_counts(summary)
    return (counts.get("done",0)+counts.get("completed",0))/summary["total"] if summary["total"] else None

def require_visible_group(queue,group,*,authorize,actor):
    result=group_summary(queue,group,authorize=authorize,actor=actor)
    if result is None:raise LookupError("Group unavailable")
    return result

def inspect_groups(queue,groups,*,authorize,actor,limit=100):
    import re
    if type(limit) is not int or not 1<=limit<=100 or not isinstance(groups,(tuple,list)) or len(groups)>limit or any(not isinstance(g,str) or not re.fullmatch("[a-f0-9]{32}",g) for g in groups) or len(set(groups))!=len(groups):raise ValueError("Invalid group selection")
    result=[]
    for group in groups:
        row=group_summary(queue,group,authorize=authorize,actor=actor)
        if row is not None:result.append(row)
    return tuple(result)

def aggregate_states(summaries):
    from collections import Counter
    result=Counter()
    for summary in summaries:result.update(validate_group_counts(summary))
    return dict(result)

def groups_report(queue,groups,*,authorize,actor,limit=100):
    rows=inspect_groups(queue,groups,authorize=authorize,actor=actor,limit=limit)
    return {"groups":rows,"states":aggregate_states(rows),"failed":failed_groups(rows),"incomplete":incomplete_groups(rows)}

def require_complete_group(queue,group,*,authorize,actor):
    result=require_visible_group(queue,group,authorize=authorize,actor=actor)
    if result["complete"] is not True or result["has_failures"] or result["cancelled"]:raise RuntimeError("Group not successfully complete")
    return result

