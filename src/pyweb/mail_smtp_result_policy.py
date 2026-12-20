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
