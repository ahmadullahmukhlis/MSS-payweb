"""Operator CLI integration for bounded Redis queue plans."""
from dataclasses import asdict
from .redis_queue_batch_dispatch import RedisSubmission,preview_submissions,dispatch_batch,submission_summary
from .redis_queue_idempotent import SubmissionConflict
from .redis_queue_inventory import queue_inventory
from .redis_queue_schedule import ScheduleChange,pending_schedule,review_schedule,apply_schedule
from .redis_queue_bulk_transitions import JobTransition,review_transitions,apply_transitions


def _rows(args,required,optional,factory):
    from .cli_redis_queue import read_dispatch_payload
    raw=read_dispatch_payload(args)
    if not isinstance(raw,list) or not 1<=len(raw)<=100:
        raise ValueError("Expected a bounded JSON row array")
    rows=[]
    for row in raw:
        if not isinstance(row,dict) or not required<=row.keys() or row.keys()-(required|optional):
            raise ValueError("Unexpected plan fields")
        rows.append(factory(**row))
    return rows


def run_plan_command(queue,args,action):
    if action=="inventory":
        return queue_inventory(queue,state=args.state,offset=args.offset,limit=args.limit),0
    if action=="schedule-status":
        return {"items":pending_schedule(queue,args.identities)},0
    if action=="batch-dispatch":
        rows=_rows(args,{"key","name"},{"payload","delay"},RedisSubmission)
        fn=dispatch_batch if args.yes else preview_submissions
        try:receipts=fn(queue,rows)
        except SubmissionConflict:return {"conflict":True},1
        return {"preview":not args.yes,"items":[asdict(r) for r in receipts],
                "summary":submission_summary(receipts)},0
    if action=="schedule-plan":
        rows=_rows(args,{"id","expected_ms","available_ms"},set(),ScheduleChange)
        review,apply=review_schedule,apply_schedule
    elif action=="transition-plan":
        rows=_rows(args,{"id","action","expected_attempt"},{"delay"},JobTransition)
        review,apply=review_transitions,apply_transitions
    else:raise ValueError("Unknown Redis plan command")
    if args.yes:
        if args.digest is None:raise ValueError("Apply requires the reviewed --digest")
        changed=apply(queue,rows,digest=args.digest,confirmed=True)
        return {"changed":changed},0 if changed else 1
    if args.digest is not None:raise ValueError("--digest requires --yes")
    result=review(queue,rows)
    return result,0 if result["ready"] else 1
