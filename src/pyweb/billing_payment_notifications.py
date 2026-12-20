"""Verified Stripe invoice authentication events, atomically queued without secrets."""
import hashlib,hmac,json,re,time
from fastapi import APIRouter,HTTPException,Request
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool
from .billing_advanced import identifier
from .persistent_webhook_inbox import consume

def _pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("Duplicate JSON key")
        result[key]=value
    return result

def _invalid(value):raise ValueError("Invalid JSON number")

def verify(body,signature,secret,*,now=None):
    if not isinstance(body,bytes) or len(body)>1048576 or not isinstance(signature,str) or len(signature)>2048:
        raise ValueError("Invalid webhook envelope")
    if not isinstance(secret,bytes) or not secret:raise ValueError("Webhook secret required")
    pairs=[part.strip().partition("=") for part in signature.split(",")]
    stamps=[value for key,sep,value in pairs if sep and key=="t"]
    hashes=[value for key,sep,value in pairs if sep and key=="v1"]
    if len(stamps)!=1 or not re.fullmatch(r"[0-9]{1,12}",stamps[0]) or not 1<=len(hashes)<=8:
        raise ValueError("Invalid signature")
    current=time.time() if now is None else now
    if abs(current-int(stamps[0]))>300:raise ValueError("Expired signature")
    digest=hmac.new(secret,stamps[0].encode()+b"."+body,hashlib.sha256).hexdigest()
    if not any(re.fullmatch(r"[a-f0-9]{64}",value) and hmac.compare_digest(digest,value) for value in hashes):
        raise ValueError("Invalid signature")
    event=json.loads(body,object_pairs_hook=_pairs,parse_constant=_invalid)
    if not isinstance(event,dict):raise ValueError("Invalid event")
    identifier(event.get("id"),"evt")
    if not isinstance(event.get("type"),str):raise ValueError("Invalid event type")
    return event

class PaymentNotifications:
    def __init__(self,queue,secret,job,*,source="stripe-payment-action"):
        if not isinstance(secret,bytes) or not secret or job not in queue.handlers:
            raise ValueError("Configured endpoint and registered queue handler required")
        if not isinstance(source,str) or not 1<=len(source)<=100:raise ValueError("Invalid source")
        self.queue,self.secret,self.job,self.source=queue,secret,job,source

    def handle(self,body,signature,*,now=None):
        event=verify(body,signature,self.secret,now=now)
        if event["type"]!="invoice.payment_action_required":return False
        data=event.get("data")
        row=data.get("object") if isinstance(data,dict) else None
        if not isinstance(row,dict) or row.get("object")!="invoice":
            raise ValueError("Invalid invoice event")
        customer=identifier(row.get("customer"),"cus")
        invoice=identifier(row.get("id"),"in")
        payment=identifier(row.get("payment_intent"),"pi")
        payload={"event_id":event["id"],"customer":customer,"invoice":invoice,"payment":payment}
        def enqueue(session,value):
            self.queue.dispatch(self.job,payload,session=session)
        for attempt in range(2):
            try:
                with self.queue.db.transaction() as s:
                    # Store only the event digest, and queue only the identifiers.
                    return consume(s,self.source,event["id"],event,enqueue)
            except IntegrityError:
                if attempt:raise

def notification_handler(billing,resolve_principal,notify):
    """Resolve recipient on the server, then recheck provider state before delivery."""
    if not callable(resolve_principal) or not callable(notify):raise TypeError("Explicit callbacks required")
    def handle(payload):
        customer=identifier(payload["customer"],"cus")
        invoice=identifier(payload["invoice"],"in")
        payment=identifier(payload["payment"],"pi")
        principal=resolve_principal(customer)
        if principal is None:return
        billing._permit(principal,customer,"intent:notify")
        row=billing._owned("/invoices",invoice,"in",customer)
        if row.get("status")!="open" or row.get("payment_intent")!=payment:return
        intent=billing._owned("/payment_intents",payment,"pi",customer)
        if intent.get("status")!="requires_action":return
        # Trusted delivery callback must deduplicate on event_id and use its own approved URL.
        notify(principal,{"event_id":payload["event_id"],"invoice":invoice,"payment":payment})
    return handle

def payment_notification_router(service):
    router=APIRouter(prefix="/billing/stripe")
    @router.post("/payment-action-webhook")
    async def receive(request:Request):
        headers=request.headers.getlist("Stripe-Signature")
        if len(headers)!=1:raise HTTPException(400,"Invalid signature")
        body=bytearray()
        async for chunk in request.stream():
            if len(body)+len(chunk)>1048576:raise HTTPException(413,"Event too large")
            body.extend(chunk)
        try:processed=await run_in_threadpool(service.handle,bytes(body),headers[0])
        except (ValueError,TypeError,KeyError,RecursionError):raise HTTPException(400,"Invalid event") from None
        return {"received":True,"processed":processed}
    return router

def validate_verification_clock(now):
    import math
    if type(now) not in (float,int) or not math.isfinite(now) or not 0<=now<=253402300799:raise ValueError("Invalid verification time")
    return now

def is_payment_action_event(event):
    if not isinstance(event,dict) or not isinstance(event.get("type"),str):raise ValueError("Invalid event")
    return event["type"]=="invoice.payment_action_required"

def validate_notification_payload(payload):
    if not isinstance(payload,dict) or set(payload)!={"event_id","customer","invoice","payment"}:raise ValueError("Invalid notification payload")
    return {key:identifier(payload[key],prefix) for key,prefix in (("event_id","evt"),("customer","cus"),("invoice","in"),("payment","pi"))}

def project_action_event(event):
    if not is_payment_action_event(event):return None
    data=event.get("data");row=data.get("object") if isinstance(data,dict) else None
    if not isinstance(row,dict) or row.get("object")!="invoice":raise ValueError("Invalid invoice event")
    return validate_notification_payload({"event_id":event.get("id"),"customer":row.get("customer"),"invoice":row.get("id"),"payment":row.get("payment_intent")})

def verified_action_payload(body,signature,secret,*,now=None):
    now=validate_verification_clock(time.time() if now is None else now)
    return project_action_event(verify(body,signature,secret,now=now))

def notification_key(payload):
    row=validate_notification_payload(payload)
    return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def notification_metadata(payload):
    row=validate_notification_payload(payload)
    return {"event_id":row["event_id"],"invoice":row["invoice"],"payment":row["payment"]}

def delivery_eligible(payload,invoice,intent):
    row=validate_notification_payload(payload)
    return isinstance(invoice,dict) and isinstance(intent,dict) and invoice.get("id")==row["invoice"] and invoice.get("customer")==row["customer"] and invoice.get("status")=="open" and invoice.get("payment_intent")==row["payment"] and intent.get("id")==row["payment"] and intent.get("customer")==row["customer"] and intent.get("status")=="requires_action"

def checked_notification_handler(billing,resolve_principal,notify):
    if not callable(resolve_principal) or not callable(notify):raise TypeError("Callbacks required")
    def handle(payload):
        row=validate_notification_payload(payload);principal=resolve_principal(row["customer"])
        if principal is None:return False
        billing._permit(principal,row["customer"],"intent:notify")
        invoice=billing._owned("/invoices",row["invoice"],"in",row["customer"])
        intent=billing._owned("/payment_intents",row["payment"],"pi",row["customer"])
        if not delivery_eligible(row,invoice,intent):return False
        notify(principal,notification_metadata(row))
        return True
    return handle

def notification_report(payload):
    if payload is None:return {"accepted":False,"key":None}
    return {"accepted":True,"key":notification_key(payload)}
