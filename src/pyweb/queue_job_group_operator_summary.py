def group_summary(queue,group,*,authorize,actor):
    import re
    if not isinstance(group,str) or not re.fullmatch("[a-f0-9]{32}",group):raise ValueError("Invalid group")
    if authorize(actor,group) is not True:return None
    result=queue.group_status(group)
    if result is None:return None
    return {key:result[key] for key in ("id","total","counts","complete","has_failures","cancelled","finished")}
