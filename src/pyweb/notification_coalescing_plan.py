from collections.abc import Mapping

def coalesce_notifications(records, *, key_fields=("recipient","topic"), maximum=10000):
    if isinstance(key_fields,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=100000:
        raise ValueError("Invalid coalescing configuration")
    from itertools import islice
    fields=tuple(islice(key_fields,33))
    if len(fields)>32:raise ValueError('Too many grouping fields')
    if not fields or any(not isinstance(f,str) or not f for f in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid key fields")
    groups={}
    for index,record in enumerate(records):
        if index>=maximum: raise ValueError("Record limit exceeded")
        if not isinstance(record,Mapping) or any(f not in record or not isinstance(record[f],str) or not record[f] for f in fields):
            raise ValueError("Missing or invalid grouping key")
        key=tuple(record[f] for f in fields)
        groups.setdefault(key,[]).append(index)
    return tuple((key,tuple(indices)) for key,indices in groups.items())


def coalesced_records(records,*,key_fields=("recipient","topic"),maximum=10000,keep="last"):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000 or keep not in ("first","last"):raise ValueError("Invalid delivery plan")
    rows=tuple(islice(records,maximum+1))
    groups=coalesce_notifications(rows,key_fields=key_fields,maximum=maximum)
    return tuple({"key":key,"count":len(indices),"record":dict(rows[indices[0 if keep=="first" else -1]])} for key,indices in groups)


def coalescing_inventory(records,*,maximum=10000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000: raise ValueError('Invalid maximum')
    rows=tuple(islice(records,maximum+1))
    if len(rows)>maximum or any(not isinstance(r,Mapping) for r in rows): raise ValueError('Invalid records')
    return tuple(dict(r) for r in rows)


def coalescing_counts(records,**options):
    return {key:len(indices) for key,indices in coalesce_notifications(records,**options)}


def coalescing_savings(records,**options):
    groups=coalesce_notifications(records,**options)
    return sum(len(indices)-1 for _,indices in groups)


def coalesced_payloads(records,**options):
    return tuple(row['record'] for row in coalesced_records(records,**options))


def coalesced_merge(records,merge,*,key_fields=('recipient','topic'),maximum=10000):
    from .orm_tools import sync_call
    if not callable(merge): raise TypeError('Expected merge callback')
    rows=coalescing_inventory(records,maximum=maximum);result=[]
    for key,indices in coalesce_notifications(rows,key_fields=key_fields,maximum=maximum):
        value=sync_call(merge,tuple(dict(rows[i]) for i in indices))
        result.append({'key':key,'count':len(indices),'payload':value})
    return tuple(result)


def coalesced_chunk_plan(records,*,batch_size=50,**options):
    if type(batch_size) is not int or not 1<=batch_size<=1000: raise ValueError('Invalid batch size')
    rows=coalesced_records(records,**options)
    return tuple(rows[i:i+batch_size] for i in range(0,len(rows),batch_size))


def coalesced_report(records,**options):
    groups=coalesce_notifications(records,**options);total=sum(len(v) for _,v in groups)
    return {'input':total,'groups':len(groups),'saved':total-len(groups)}


def coalesced_select(records,keys,**options):
    if not isinstance(keys,(tuple,list,set,frozenset)) or len(keys)>1000 or any(not isinstance(k,tuple) for k in keys): raise ValueError('Invalid group selection')
    return tuple(r for r in coalesced_records(records,**options) if r['key'] in keys)


def coalesced_require_limit(records,limit,**options):
    if type(limit) is not int or not 0<=limit<=100000: raise ValueError('Invalid limit')
    result=coalesced_records(records,**options)
    if len(result)>limit: raise ValueError('Delivery budget exceeded')
    return result


def coalesced_dispatch(records,send,*,authorize,**options):
    from .orm_tools import sync_call
    if not callable(send) or not callable(authorize): raise TypeError('Expected callbacks')
    result=[]
    for row in coalesced_records(records,**options):
        if sync_call(authorize,row['key'],dict(row['record'])) is True: result.append(sync_call(send,dict(row['record'])))
    return tuple(result)

def coalescing_window_seconds(seconds):
    if type(seconds) is not int or not 1<=seconds<=86400:raise ValueError("Invalid window")
    return seconds

def coalescing_timed_inventory(records,*,timestamp="created_at",maximum=10000):
    from datetime import datetime,timezone
    rows=coalescing_inventory(records,maximum=maximum)
    for r in rows:
        value=r.get(timestamp)
        if not isinstance(value,datetime) or value.utcoffset() is None:raise ValueError("Aware timestamp required")
        r[timestamp]=value.astimezone(timezone.utc)
    return rows

def coalescing_window_groups(records,*,seconds=60,timestamp="created_at",key_fields=("recipient","topic"),maximum=10000):
    from datetime import timedelta
    seconds=coalescing_window_seconds(seconds)
    rows=coalescing_timed_inventory(records,timestamp=timestamp,maximum=maximum)
    groups=[]
    for key,indices in coalesce_notifications(rows,key_fields=key_fields,maximum=maximum):
        current=[];start=None
        for i in sorted(indices,key=lambda i:(rows[i][timestamp],i)):
            stamp=rows[i][timestamp]
            if start is None or stamp>=start+timedelta(seconds=seconds):
                if current:groups.append((key,tuple(current)))
                start=stamp;current=[]
            current.append(i)
        if current:groups.append((key,tuple(current)))
    return tuple(groups)

def coalescing_window_plan(records,*,keep="last",timestamp="created_at",maximum=10000,**options):
    if keep not in ("first","last"):raise ValueError("Invalid selection")
    rows=coalescing_timed_inventory(records,timestamp=timestamp,maximum=maximum)
    return tuple({"key":k,"count":len(ids),"first":rows[ids[0]][timestamp],"last":rows[ids[-1]][timestamp],"record":rows[ids[0 if keep=="first" else -1]]} for k,ids in coalescing_window_groups(rows,timestamp=timestamp,maximum=maximum,**options))

def coalescing_window_report(records,**options):
    rows=coalescing_window_plan(records,**options);total=sum(v["count"] for v in rows)
    return {"input":total,"deliveries":len(rows),"saved":total-len(rows)}

def coalescing_window_due(records,now,*,seconds=60,**options):
    from datetime import timedelta
    if now.utcoffset() is None:raise ValueError("Timezone required")
    return tuple(r for r in coalescing_window_plan(records,seconds=seconds,**options) if r["first"]+timedelta(seconds=seconds)<=now)

def coalescing_window_waiting(records,now,*,seconds=60,**options):
    from datetime import timedelta
    if now.utcoffset() is None:raise ValueError("Timezone required")
    return tuple(r for r in coalescing_window_plan(records,seconds=seconds,**options) if r["first"]+timedelta(seconds=seconds)>now)

def coalescing_window_deadline(row,seconds):
    from datetime import timedelta
    return row["first"]+timedelta(seconds=coalescing_window_seconds(seconds))

def coalescing_window_dispatch(records,now,send,*,authorize,seconds=60,**options):
    from .orm_tools import sync_call
    if not callable(send) or not callable(authorize):raise TypeError("Expected callbacks")
    return tuple(sync_call(send,dict(r["record"])) for r in coalescing_window_due(records,now,seconds=seconds,**options) if sync_call(authorize,r["key"],dict(r["record"])) is True)

def coalescing_window_next(records,now,*,seconds=60,**options):
    return min((coalescing_window_deadline(r,seconds) for r in coalescing_window_waiting(records,now,seconds=seconds,**options)),default=None)


def coalesce_ranked(records,*,key_fields=('recipient','topic'),priority='priority',created='created',maximum=10000):
    data=coalescing_inventory(records,maximum=maximum)
    if any(type(v.get(priority)) is not int or type(v.get(created)) is not int or v[created]<0 for v in data):raise ValueError('Invalid priority record')
    return tuple({'key':k,'count':len(ids),'record':dict(data[max(ids,key=lambda i:(data[i][priority],data[i][created],i))])} for k,ids in coalesce_notifications(data,key_fields=key_fields,maximum=maximum))

def coalesce_time_windows(records,*,seconds,created='created',key_fields=('recipient','topic'),maximum=10000):
    if type(seconds) is not int or not 1<=seconds<=86400 or isinstance(key_fields,(str,bytes)):raise ValueError('Invalid window')
    data=coalescing_inventory(records,maximum=maximum);groups={}
    for key,indices in coalesce_notifications(data,key_fields=key_fields,maximum=maximum):
        for i in indices:
            stamp=data[i].get(created)
            if type(stamp) is not int or stamp<0:raise ValueError('Invalid timestamp')
            groups.setdefault((*key,stamp//seconds),[]).append(i)
    return tuple((k,tuple(v)) for k,v in groups.items())

def coalesced_window_records(records,*,seconds,keep='last',maximum=10000,**options):
    if keep not in ('first','last'):raise ValueError('Invalid strategy')
    data=coalescing_inventory(records,maximum=maximum)
    return tuple({'key':k,'count':len(ids),'record':data[ids[0 if keep=='first' else -1]]} for k,ids in coalesce_time_windows(data,seconds=seconds,maximum=maximum,**options))

def coalesce_expired_partition(records,*,now,expiry='expires',maximum=10000):
    if type(now) is not int or now<0:raise ValueError('Invalid clock')
    data=coalescing_inventory(records,maximum=maximum)
    if any(type(v.get(expiry)) is not int or v[expiry]<0 for v in data):raise ValueError('Invalid expiry')
    return {'active':tuple(v for v in data if v[expiry]>now),'expired':tuple(v for v in data if v[expiry]<=now)}

def coalesce_active_ranked(records,*,now,expiry='expires',maximum=10000,**options):
    data=coalesce_expired_partition(records,now=now,expiry=expiry,maximum=maximum)
    return coalesce_ranked(data['active'],maximum=maximum,**options)

def coalesce_group_budget(records,*,maximum_groups,**options):
    if type(maximum_groups) is not int or maximum_groups<0:raise ValueError('Invalid budget')
    data=coalesce_ranked(records,**options)
    if len(data)>maximum_groups:raise ValueError('Group budget exceeded')
    return data

def coalesce_ranked_authorized(records,*,actor,authorize,**options):
    from .orm_tools import sync_call
    data=coalesce_ranked(records,**options)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,v['key'],dict(v['record'])) is not True for v in data):raise PermissionError('Delivery denied')
    return data

def coalesce_ranked_dispatch(records,send,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if not callable(send):raise TypeError('Expected sender')
    data=coalesce_ranked_authorized(records,actor=actor,authorize=authorize,**options)
    return tuple(sync_call(send,dict(v['record'])) for v in data)

def coalesce_ranked_report(records,**options):
    data=coalesce_ranked(records,**options);total=sum(v['count'] for v in data)
    return {'records':total,'groups':len(data),'saved':total-len(data)}

def coalesce_window_report(records,*,seconds,**options):
    groups=coalesced_window_records(records,seconds=seconds,**options)
    return {'groups':len(groups),'records':sum(v['count'] for v in groups),'largest':max((v['count'] for v in groups),default=0)}
