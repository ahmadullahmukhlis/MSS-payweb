from dataclasses import dataclass

@dataclass(frozen=True)
class SMTPResult:
    code:int
    def __post_init__(self):
        if type(self.code) is not int or not 200<=self.code<=599:
            raise ValueError("Invalid SMTP response")
    @property
    def accepted(self): return 200<=self.code<300
    @property
    def retryable(self): return 400<=self.code<500
    @property
    def permanent_failure(self): return 500<=self.code<600
    @property
    def category(self):
        return {2:"accepted",3:"intermediate",4:"temporary_failure",5:"permanent_failure"}[self.code//100]


def recipient_outcomes(responses,*,maximum=1000):
    if not isinstance(responses,dict) or type(maximum) is not int or not 1<=maximum<=10000 or len(responses)>maximum:
        raise ValueError("Invalid recipient responses")
    groups={"accepted":[],"retry":[],"failed":[],"intermediate":[]}
    for recipient,code in responses.items():
        if not isinstance(recipient,str) or not 1<=len(recipient)<=320 or any(ord(c)<32 or ord(c)==127 for c in recipient):raise ValueError("Invalid recipient")
        result=SMTPResult(code)
        category="accepted" if result.accepted else "retry" if result.retryable else "failed" if result.permanent_failure else "intermediate"
        groups[category].append(recipient)
    return {key:tuple(values) for key,values in groups.items()}


def smtp_code(value):
    if isinstance(value,SMTPResult): return value.code
    return SMTPResult(value).code


def smtp_response_category(value):
    return SMTPResult(smtp_code(value)).category


def smtp_recipient_report(responses):
    rows=recipient_outcomes(responses)
    return {'total':len(responses),'counts':{k:len(v) for k,v in rows.items()},'groups':rows}


def smtp_retry_plan(responses,*,attempt,maximum_attempts=5,base_seconds=30,cap_seconds=3600):
    if any(type(v) is not int for v in (attempt,maximum_attempts,base_seconds,cap_seconds)) or not 1<=attempt<=maximum_attempts<=100 or not 1<=base_seconds<=cap_seconds<=86400: raise ValueError('Invalid retry policy')
    rows=recipient_outcomes(responses);retry=rows['retry'] if attempt<maximum_attempts else ()
    return {'retry':retry,'exhausted':rows['retry'] if not retry else (), 'delay_seconds':min(cap_seconds,base_seconds*2**(attempt-1)) if retry else None}


def smtp_delivery_complete(responses):
    groups=recipient_outcomes(responses)
    return bool(groups['accepted']) and not any(groups[k] for k in ('retry','failed','intermediate'))


def smtp_require_accepted(responses):
    if not smtp_delivery_complete(responses): raise RuntimeError('Delivery incomplete')
    return tuple(recipient_outcomes(responses)['accepted'])


def smtp_merge_retry_results(previous,current):
    old=recipient_outcomes(previous);recipient_outcomes(current)
    if not set(current)<=set(old['retry']): raise ValueError('Unexpected retry recipient')
    return {**previous,**current}


def smtp_refusal_codes(refusals):
    if not isinstance(refusals,dict) or len(refusals)>10000: raise ValueError('Invalid refusals')
    rows={}
    for key,row in refusals.items():
        if not isinstance(row,(tuple,list)) or len(row)!=2: raise ValueError('Invalid refusal')
        code=smtp_code(row[0])
        if code<400: raise ValueError('Expected refusal code')
        rows[key]=code
    recipient_outcomes(rows)
    return rows


def smtp_sendmail_outcomes(recipients,refusals):
    if not isinstance(recipients,(list,tuple)) or len(recipients)>10000 or len(set(recipients))!=len(recipients): raise ValueError('Invalid recipients')
    rows=smtp_refusal_codes(refusals)
    if not rows.keys()<=set(recipients): raise ValueError('Unknown refused recipient')
    result={k:rows.get(k,250) for k in recipients};recipient_outcomes(result,maximum=10000)
    return result


def smtp_outcome_counts(responses):
    return smtp_recipient_report(responses)['counts']

def smtp_accepted_recipients(responses):
    return recipient_outcomes(responses)['accepted']

def smtp_retry_recipients(responses):
    return recipient_outcomes(responses)['retry']

def smtp_failed_recipients(responses):
    return recipient_outcomes(responses)['failed']

def smtp_pending_recipients(responses):
    return recipient_outcomes(responses)['intermediate']

def smtp_accepted_ratio(responses):
    from fractions import Fraction
    accepted=smtp_accepted_recipients(responses)
    return Fraction(len(accepted),len(responses)) if responses else None

def smtp_select_responses(responses,recipients):
    recipient_outcomes(responses)
    if not isinstance(recipients,(tuple,list)) or len(recipients)>1000 or any(not isinstance(k,str) or k not in responses for k in recipients): raise ValueError('Invalid recipient selection')
    return {k:responses[k] for k in recipients}

def smtp_retry_responses(responses):
    return smtp_select_responses(responses,list(smtp_retry_recipients(responses)))

def smtp_require_final(responses):
    if smtp_pending_recipients(responses): raise ValueError('Intermediate response remains')
    return dict(responses)

def smtp_retry_merge_report(previous,current):
    merged=smtp_merge_retry_results(previous,current)
    return {'responses':merged,'report':smtp_recipient_report(merged)}

def smtp_failure_budget(responses,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid failure budget')
    if len(smtp_failed_recipients(responses))>maximum: raise RuntimeError('Permanent failure budget exceeded')
    return dict(responses)
