"""Authorize a complete requested channel inventory before callers subscribe."""
from itertools import islice
from .broadcast_channel_pattern_policy import ChannelPolicy

def authorize_channels(policy,user,channels,*,maximum=32):
    if not isinstance(policy,ChannelPolicy) or type(maximum) is not int or not 1<=maximum<=100:
        raise ValueError("Invalid channel admission policy")
    if isinstance(channels,str): raise ValueError("Expected channel collection")
    rows=list(islice(channels,maximum+1))
    if not rows or len(rows)>maximum or any(not isinstance(c,str) or not 1<=len(c)<=160 for c in rows) or len(set(rows))!=len(rows):
        raise ValueError("Invalid channel inventory")
    if not all(policy(user,c) for c in rows):
        raise PermissionError("Channel subscription denied")
    return tuple(rows)


def channel_inventory(channels,*,maximum=32):
    if isinstance(channels,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=100: raise ValueError('Invalid inventory')
    rows=tuple(islice(channels,maximum+1))
    if len(rows)>maximum or any(not isinstance(c,str) or not 1<=len(c)<=160 for c in rows) or len(set(rows))!=len(rows): raise ValueError('Invalid channels')
    return rows


def subscription_changes(current,requested,*,maximum=32):
    a,b=map(lambda v:channel_inventory(v,maximum=maximum),(current,requested))
    return {'join':tuple(c for c in b if c not in a),'leave':tuple(c for c in a if c not in b),'keep':tuple(c for c in b if c in a)}


def authorized_subscription_changes(policy,user,current,requested,*,maximum=32):
    rows=channel_inventory(requested,maximum=maximum)
    if rows: authorize_channels(policy,user,rows,maximum=maximum)
    return subscription_changes(current,rows,maximum=maximum)


def subscription_report(policy,user,channels,*,maximum=32):
    if not isinstance(policy,ChannelPolicy): raise ValueError('Invalid policy')
    rows=channel_inventory(channels,maximum=maximum)
    return {'allowed':tuple(c for c in rows if policy(user,c)),'denied':tuple(c for c in rows if not policy(user,c))}


def authorized_channel_union(policy,user,current,additional,*,maximum=32):
    a,b=map(lambda v:channel_inventory(v,maximum=maximum),(current,additional))
    rows=tuple(dict.fromkeys((*a,*b)))
    return authorize_channels(policy,user,rows,maximum=maximum) if rows else ()


def authorized_channel_filter(policy,user,channels,*,maximum=32):
    if not isinstance(policy,ChannelPolicy): raise ValueError('Invalid policy')
    return tuple(c for c in channel_inventory(channels,maximum=maximum) if policy(user,c))


def revoke_denied_channels(policy,user,channels,*,maximum=32):
    rows=channel_inventory(channels,maximum=maximum);allowed=authorized_channel_filter(policy,user,rows,maximum=maximum)
    return subscription_changes(rows,allowed,maximum=maximum)


def require_subscription(policy,user,channel,current,*,maximum=32):
    if channel not in channel_inventory(current,maximum=maximum): raise PermissionError('Not subscribed')
    return authorize_channels(policy,user,[channel],maximum=maximum)[0]


def subscription_capacity(channels,*,maximum=32):
    return maximum-len(channel_inventory(channels,maximum=maximum))


def subscribe_batch(policy,user,channels,subscribe,unsubscribe,*,maximum=32):
    if not callable(subscribe) or not callable(unsubscribe): raise TypeError('Expected subscription callbacks')
    rows=authorize_channels(policy,user,channels,maximum=maximum);completed=[]
    try:
        for c in rows:
            subscribe(c);completed.append(c)
    except Exception as exc:
        errors=[exc]
        for c in reversed(completed):
            try: unsubscribe(c)
            except Exception as cleanup: errors.append(cleanup)
        if len(errors)>1: raise ExceptionGroup('Subscription rollback failed',errors)
        raise
    return tuple(completed)


def subscription_plan(policy,user,current,requested,*,maximum=32):
    if user is None: raise PermissionError('Authentication required')
    return authorized_subscription_changes(policy,user,current,requested,maximum=maximum)


def subscription_plan_size(plan):
    if not isinstance(plan,dict) or set(plan)!={'join','leave','keep'}: raise ValueError('Invalid plan')
    rows={k:channel_inventory(v,maximum=100) for k,v in plan.items()}
    if sum(map(len,rows.values()))!=len(set(v for group in rows.values() for v in group)): raise ValueError('Overlapping plan')
    return {k:len(v) for k,v in rows.items()}


def subscription_apply(policy,user,current,requested,subscribe,unsubscribe,*,maximum=32):
    from .orm_tools import sync_call
    if not callable(subscribe) or not callable(unsubscribe): raise TypeError('Callbacks required')
    plan=subscription_plan(policy,user,current,requested,maximum=maximum);done=[]
    try:
        for channel in plan['leave']:
            sync_call(unsubscribe,channel);done.append((channel,subscribe))
        for channel in plan['join']:
            sync_call(subscribe,channel);done.append((channel,unsubscribe))
    except Exception as exc:
        errors=[exc]
        for channel,undo in reversed(done):
            try:
                if undo is subscribe and not policy(user,channel): continue
                sync_call(undo,channel)
            except Exception as rollback: errors.append(rollback)
        if len(errors)>1: raise ExceptionGroup('Subscription rollback failed',errors)
        raise
    return channel_inventory(requested,maximum=maximum) if isinstance(requested,(tuple,list)) else tuple((*plan['keep'],*plan['join']))


def subscription_remove(current,removed,*,maximum=32):
    a,b=(channel_inventory(v,maximum=maximum) for v in (current,removed))
    if not set(b)<=set(a): raise ValueError('Unknown subscription')
    return tuple(k for k in a if k not in b)


def subscription_replace(policy,user,current,old,new,*,maximum=32):
    rows=channel_inventory(current,maximum=maximum)
    if old not in rows or new in rows and new!=old: raise ValueError('Invalid replacement')
    return authorize_channels(policy,user,tuple(new if v==old else v for v in rows),maximum=maximum)


def subscription_groups(policy,user,groups,*,maximum=32):
    if not isinstance(groups,dict) or len(groups)>32: raise ValueError('Invalid groups')
    rows={k:channel_inventory(v,maximum=maximum) for k,v in groups.items()};all_channels=tuple(dict.fromkeys(v for group in rows.values() for v in group))
    if all_channels: authorize_channels(policy,user,all_channels,maximum=maximum)
    return rows


def subscription_reconcile(policy,user,current,unsubscribe,*,maximum=32):
    from .orm_tools import sync_call
    if not callable(unsubscribe): raise TypeError('Callback required')
    rows=channel_inventory(current,maximum=maximum);allowed=authorized_channel_filter(policy,user,rows,maximum=maximum)
    for channel in rows:
        if channel not in allowed: sync_call(unsubscribe,channel)
    return allowed


def subscription_required(policy,user,current,required,*,maximum=32):
    rows=channel_inventory(required,maximum=maximum)
    return tuple(require_subscription(policy,user,v,current,maximum=maximum) for v in rows)


def subscription_available(policy,user,current,candidates,*,maximum=32):
    rows=channel_inventory(current,maximum=maximum);allowed=authorized_channel_filter(policy,user,candidates,maximum=maximum)
    return tuple(v for v in allowed if v not in rows)[:maximum-len(rows)]


def subscription_policy_report(policy,user,current,requested,*,maximum=32):
    rows=channel_inventory(requested,maximum=maximum);report=subscription_report(policy,user,rows,maximum=maximum)
    return {**report,'changes':subscription_changes(current,report['allowed'],maximum=maximum)}

def subscription_checkpoint(channels,*,maximum=32):
    import json,hashlib
    rows=channel_inventory(channels,maximum=maximum)
    return {'channels':rows,'digest':hashlib.sha256(json.dumps(rows).encode()).hexdigest()}

def subscription_checkpoint_restore(document,*,maximum=32):
    if not isinstance(document,dict) or set(document)!={'channels','digest'}:raise ValueError('Invalid checkpoint')
    row=subscription_checkpoint(document['channels'],maximum=maximum)
    if row['digest']!=document['digest']:raise ValueError('Checkpoint mismatch')
    return row['channels']

def subscription_plan_from_checkpoints(policy,user,current,requested,*,maximum=32):
    a=subscription_checkpoint_restore(current,maximum=maximum);b=subscription_checkpoint_restore(requested,maximum=maximum)
    return subscription_plan(policy,user,a,b,maximum=maximum)

async def subscription_async_call(callback,*args):
    import inspect
    if not callable(callback):raise TypeError('Expected callback')
    result=callback(*args)
    return await result if inspect.isawaitable(result) else result

async def subscription_apply_async(policy,user,current,requested,subscribe,unsubscribe,*,maximum=32):
    if not callable(subscribe) or not callable(unsubscribe):raise TypeError('Expected callbacks')
    wanted=channel_inventory(requested,maximum=maximum);plan=subscription_plan(policy,user,current,wanted,maximum=maximum);done=[]
    try:
        for k in plan['leave']:await subscription_async_call(unsubscribe,k);done.append((k,subscribe))
        for k in plan['join']:await subscription_async_call(subscribe,k);done.append((k,unsubscribe))
    except Exception as exc:
        errors=[exc]
        for k,undo in reversed(done):
            try:
                if undo is subscribe and not policy(user,k):continue
                await subscription_async_call(undo,k)
            except Exception as e:errors.append(e)
        if len(errors)>1:raise ExceptionGroup('Subscription rollback failed',errors)
        raise
    return wanted

async def subscription_apply_checkpoint_async(policy,user,current,requested,subscribe,unsubscribe,*,maximum=32):
    a=subscription_checkpoint_restore(current,maximum=maximum);b=subscription_checkpoint_restore(requested,maximum=maximum)
    return subscription_checkpoint(await subscription_apply_async(policy,user,a,b,subscribe,unsubscribe,maximum=maximum),maximum=maximum)

async def subscription_reconcile_async(policy,user,current,unsubscribe,*,maximum=32):
    if not callable(unsubscribe):raise TypeError('Expected callback')
    rows=channel_inventory(current,maximum=maximum);allowed=authorized_channel_filter(policy,user,rows,maximum=maximum)
    for k in rows:
        if k not in allowed:await subscription_async_call(unsubscribe,k)
    return allowed

def subscription_transition_budget(plan,*,maximum_changes):
    if type(maximum_changes) is not int or maximum_changes<0:raise ValueError('Invalid budget')
    sizes=subscription_plan_size(plan)
    if sizes['join']+sizes['leave']>maximum_changes:raise ValueError('Subscription change budget exceeded')
    return plan

async def subscription_async_report(policy,user,current,requested,subscribe,unsubscribe,**options):
    maximum=options.get('maximum',32);a=channel_inventory(current,maximum=maximum);b=channel_inventory(requested,maximum=maximum)
    result=await subscription_apply_async(policy,user,a,b,subscribe,unsubscribe,**options)
    return {'channels':result,'changes':subscription_changes(a,result,maximum=maximum)}

def subscription_require_checkpoint(current,document,*,maximum=32):
    rows=channel_inventory(current,maximum=maximum)
    if rows!=subscription_checkpoint_restore(document,maximum=maximum):raise ValueError('Current subscriptions changed')
    return rows
