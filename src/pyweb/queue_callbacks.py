"""Durable, one-shot batch and chain notifications using ordinary queue jobs."""
import json
import time
from sqlalchemy import and_, or_, select, update
from sqlalchemy.orm import aliased
from .queue import Job

EVENTS = {'success': -1, 'failure': -2, 'finally': -3}
WAITING = 'callback_waiting'
SKIPPED = 'callback_skipped'


def members(model=Job):
    return or_(model.chain_step.is_(None), model.chain_step >= 0)


def callbacks(model=Job):
    return model.chain_step < 0


def add_callbacks(session, group, handlers):
    for event, name in handlers.items():
        if name is not None:
            session.add(Job(name=name, group_id=group, chain_step=EVENTS[event],
                payload=json.dumps({'group_id': group, 'event': event}),
                state=WAITING, available=int(time.time())))


def lock_group(session, group):
    # A write acquires the group rows on SQLite as well as on server databases.
    result=session.execute(update(Job).where(Job.group_id == group).values(group_id=Job.group_id))
    result.close()


def settle_locked(session, group):
    """Caller owns the group write lock. Read current rows, not an old snapshot."""
    result=session.scalars(select(Job).where(Job.group_id == group).order_by(Job.id)
                                .with_for_update().execution_options(populate_existing=True))
    try:rows=list(result)
    finally:result.close()
    states = [row.state for row in rows if row.chain_step is None or row.chain_step >= 0]
    if not states:
        return 0
    success = all(state == 'done' for state in states)
    failure = 'failed' in states
    cancelled = 'cancelled' in states
    finished = not any(state in ('pending', 'running') for state in states) and ('waiting' not in states or failure)
    promoted = 0
    for row in rows:
        if row.state != WAITING or row.chain_step not in EVENTS.values():
            continue
        event = row.chain_step
        ready = (event == EVENTS['success'] and success or
                 event == EVENTS['failure'] and failure or
                 event == EVENTS['finally'] and finished)
        if ready:
            row.state = 'pending'
            row.available = int(time.time())
            promoted += 1
        elif (event == EVENTS['success'] and cancelled or
              event == EVENTS['failure'] and (success or cancelled)):
            row.state = SKIPPED
    session.flush()
    return promoted


def reconcile(db, limit=100, *, group=None):
    """Find actionable groups, then recheck under a write lock before promotion."""
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid reconciliation limit")
    if group is not None:
        import re
        if not isinstance(group,str) or not re.fullmatch(r"[a-f0-9]{32}",group):
            raise ValueError("Invalid callback group")
    callback = aliased(Job)
    member = aliased(Job)

    def has(*conditions):
        return select(1).where(member.group_id == callback.group_id, members(member), *conditions).correlate(callback).exists()

    exists = has()
    success = exists & ~has(member.state != 'done')
    failure = has(member.state == 'failed')
    cancelled = has(member.state == 'cancelled')
    finished = exists & ~has(member.state.in_(('pending', 'running'))) & (~has(member.state == 'waiting') | failure)
    ready = or_(and_(callback.chain_step == EVENTS['success'], success | cancelled),
                and_(callback.chain_step == EVENTS['failure'], failure | success | cancelled),
                and_(callback.chain_step == EVENTS['finally'], finished))
    selection=select(callback.group_id).where(callback.state == WAITING,callback.group_id.is_not(None),ready)
    if group is not None:selection=selection.where(callback.group_id==group)
    with db.transaction() as session:
        result=session.scalars(selection.distinct().order_by(callback.group_id).limit(limit))
        try:groups=list(result)
        finally:result.close()
    promoted = 0
    for group in groups:
        with db.transaction() as session:
            lock_group(session, group)
            promoted += settle_locked(session, group)
    return promoted


def status(db, group):
    with db.transaction() as session:
        result=session.scalars(select(Job).where(Job.group_id == group, callbacks()))
        try:rows=list(result)
        finally:result.close()
        return {event: {'job_id': row.id, 'state': row.state, 'attempts': row.attempts}
                for row in rows for event, step in EVENTS.items() if row.chain_step == step}
