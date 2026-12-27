"""Signed Paddle webhook subscription projection and durable event deduplication."""
from datetime import datetime,timezone
from sqlalchemy import String,BigInteger,select,update
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from fastapi import APIRouter,Request,HTTPException
from starlette.concurrency import run_in_threadpool
from .database import Model
from .cashier_paddle import verify_webhook,_id
from .persistent_webhook_inbox import InboxEvent,consume

class PaddleSubscription(Model):
    __tablename__="pyweb_paddle_subscriptions"
    id:Mapped[str]=mapped_column(String(30),primary_key=True)
    customer:Mapped[str]=mapped_column(String(30),index=True)
    status:Mapped[str]=mapped_column(String(20))
    event_us:Mapped[int]=mapped_column(BigInteger)

def event_time(value):
    if not isinstance(value,str) or len(value)>40:raise ValueError("Invalid occurrence time")
    stamp=datetime.fromisoformat(value.replace("Z","+00:00"))
    if stamp.tzinfo is None:raise ValueError("Timezone required")
    delta=stamp.astimezone(timezone.utc)-datetime(1970,1,1,tzinfo=timezone.utc)
    result=(delta.days*86400+delta.seconds)*1000000+delta.microseconds
    if result<0:raise ValueError("Invalid occurrence time")
    return result

class PaddleSubscriptions:
    def __init__(self,db,secret,*,source="paddle"):
        if not isinstance(secret,bytes) or not secret:raise ValueError("Webhook secret required")
        if not isinstance(source,str) or not 1<=len(source)<=100:raise ValueError("Invalid source")
        self.db,self.secret,self.source=db,secret,source

    def _project(self,s,event):
        if event["event_type"] not in {"subscription.created","subscription.updated","subscription.activated","subscription.canceled","subscription.paused","subscription.resumed","subscription.past_due","subscription.trialing"}:return
        data=event["data"]
        identity,customer=_id(data.get("id"),"sub"),_id(data.get("customer_id"),"ctm")
        status=data.get("status")
        if status not in {"active","trialing","paused","past_due","canceled"}:raise ValueError("Invalid subscription status")
        stamp=event_time(event.get("occurred_at"))
        existing=s.get(PaddleSubscription,identity,with_for_update=True)
        if existing is None:
            s.add(PaddleSubscription(id=identity,customer=customer,status=status,event_us=stamp))
            s.flush()
        elif existing.customer!=customer:
            raise ValueError("Subscription ownership changed")
        elif existing.event_us<stamp:
            s.execute(update(PaddleSubscription).where(PaddleSubscription.id==identity,PaddleSubscription.event_us<stamp).values(status=status,event_us=stamp))
        elif existing.event_us==stamp and existing.status!=status:
            raise ValueError("Ambiguous subscription event order; reconcile provider state")

    def handle(self,body,signature,*,now=None):
        event=verify_webhook(body,signature,self.secret,now=now)
        # Retry once after a concurrent event or subscription insert rolls back.
        for attempt in range(2):
            try:
                with self.db.transaction() as s:
                    return consume(s,self.source,event["event_id"],event,self._project)
            except IntegrityError:
                if attempt:raise

    def page(self,customer,*,after="",limit=20,status=None,observed_after=None):
        _id(customer,"ctm")
        if after!="":_id(after,"sub")
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page")
        conditions=[PaddleSubscription.customer==customer,PaddleSubscription.id>after]
        if status is not None:
            if status not in ('active','trialing','paused','past_due','canceled'):raise ValueError('Invalid subscription status')
            conditions.append(PaddleSubscription.status==status)
        if observed_after is not None:
            if type(observed_after) is not int or not 0<=observed_after<2**63:raise ValueError('Invalid observation boundary')
            conditions.append(PaddleSubscription.event_us>observed_after)
        with self.db.transaction() as s:
            rows=list(s.scalars(select(PaddleSubscription).where(*conditions).order_by(PaddleSubscription.id).limit(limit+1)))
            result=[{"id":r.id,"status":r.status,"event_us":r.event_us} for r in rows[:limit]]
        return {"data":result,"next_after":result[-1]["id"] if len(rows)>limit else None}

    def get(self,customer,subscription):
        _id(customer,'ctm');_id(subscription,'sub')
        with self.db.transaction() as s:
            row=s.scalar(select(PaddleSubscription).where(PaddleSubscription.customer==customer,PaddleSubscription.id==subscription))
            return None if row is None else {'id':row.id,'status':row.status,'event_us':row.event_us}

    def count(self,customer,*,status=None):
        from sqlalchemy import func
        _id(customer,'ctm')
        stmt=select(func.count()).select_from(PaddleSubscription).where(PaddleSubscription.customer==customer)
        if status is not None:
            if status not in ('active','trialing','paused','past_due','canceled'):raise ValueError('Invalid subscription status')
            stmt=stmt.where(PaddleSubscription.status==status)
        with self.db.transaction() as s:return s.scalar(stmt)

def webhook_router(service):
    router=APIRouter(prefix="/billing/paddle")
    @router.post("/webhook")
    async def receive(request:Request):
        signatures=request.headers.getlist("Paddle-Signature")
        if len(signatures)!=1:raise HTTPException(400,"Invalid signature")
        body=bytearray()
        async for chunk in request.stream():
            if len(body)+len(chunk)>1048576:raise HTTPException(413,"Event too large")
            body.extend(chunk)
        try:processed=await run_in_threadpool(service.handle,bytes(body),signatures[0])
        except (ValueError,TypeError,KeyError,RecursionError):raise HTTPException(400,"Invalid event") from None
        return {"received":True,"processed":processed}
    return router


def subscription_status_summary(service,customer,*,observed_after=None):
    from sqlalchemy import func
    if not isinstance(service,PaddleSubscriptions):raise TypeError("Expected subscription service")
    _id(customer,"ctm")
    states=("active","trialing","paused","past_due","canceled")
    stmt=select(PaddleSubscription.status,func.count(),func.max(PaddleSubscription.event_us)).where(PaddleSubscription.customer==customer)
    if observed_after is not None:
        if type(observed_after) is not int or not 0<=observed_after<2**63:raise ValueError("Invalid observation boundary")
        stmt=stmt.where(PaddleSubscription.event_us>observed_after)
    counts=dict.fromkeys(states,0)
    latest=None
    with service.db.transaction() as session:
        for state,count,stamp in session.execute(stmt.group_by(PaddleSubscription.status)):
            if state not in counts:raise ValueError("Unknown subscription status")
            counts[state]=count
            latest=stamp if latest is None else max(latest,stamp)
    return {"counts":counts,"total":sum(counts.values()),"active_or_trialing":counts["active"]+counts["trialing"],"latest_event_us":latest}


def subscription_entitlement(service,customer,subscription,*,allow_trial=True,observed_since=None):
    """Inspect a local webhook projection; this is not a live provider check."""
    if not isinstance(service,PaddleSubscriptions):raise TypeError("Expected subscription service")
    if type(allow_trial) is not bool:raise ValueError("Invalid trial policy")
    if observed_since is not None and (type(observed_since) is not int or not 0<=observed_since<2**63):
        raise ValueError("Invalid observation boundary")
    row=service.get(customer,subscription)
    if row is None:return {"allowed":False,"reason":"missing","subscription":None}
    state=row["status"]
    if state not in ("active","trialing","paused","past_due","canceled"):
        raise ValueError("Unknown subscription status")
    if observed_since is not None and row["event_us"]<observed_since:
        reason="stale"
    elif state=="active" or state=="trialing" and allow_trial:
        reason="eligible"
    elif state=="trialing":
        reason="trial_disabled"
    else:
        reason=state
    return {"allowed":reason=="eligible","reason":reason,"subscription":row}

def require_subscription_entitlement(service,customer,subscription,**policy):
    result=subscription_entitlement(service,customer,subscription,**policy)
    if not result["allowed"]:raise PermissionError("Subscription entitlement unavailable")
    return result["subscription"]
