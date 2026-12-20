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
