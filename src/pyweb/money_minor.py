from decimal import Decimal,ROUND_HALF_EVEN
from dataclasses import dataclass
def _int(value):
    if type(value) is not int:raise TypeError("Expected integer minor units")
    return value
def to_minor(value,places=2):
    if type(places) is not int or not 0<=places<=8:raise ValueError("Invalid scale")
    if isinstance(value,(float,bool)):raise TypeError("Use decimal strings")
    d=Decimal(value)
    if not d.is_finite():raise ValueError("Nonfinite amount")
    return int(d.scaleb(places).to_integral_value(rounding=ROUND_HALF_EVEN))
def from_minor(value,places=2):
    if type(places) is not int or not 0<=places<=8:raise ValueError("Invalid scale")
    return Decimal(_int(value)).scaleb(-places)
def add_minor(*values):return sum(_int(v) for v in values)
def subtract_minor(a,b):return _int(a)-_int(b)
def multiply_minor(value,factor):
    if isinstance(factor,(float,bool)):raise TypeError("Use decimal factor")
    return to_minor(Decimal(_int(value))*Decimal(factor),0)
def percentage_minor(value,percent):
    if isinstance(percent,(float,bool)):raise TypeError("Use decimal percentage")
    return multiply_minor(value,Decimal(percent)/100)
def split_minor(value,parts):
    if type(parts) is not int or not 1<=parts<=10000:raise ValueError("Invalid parts")
    sign=-1 if _int(value)<0 else 1
    base,rem=divmod(abs(value),parts)
    return [sign*(base+(i<rem)) for i in range(parts)]
def allocate_minor(value,weights):
    _int(value)
    if not weights or len(weights)>10000 or any(type(w) is not int or w<0 for w in weights) or not sum(weights):raise ValueError("Invalid weights")
    total=sum(weights);sign=-1 if value<0 else 1
    shares=[divmod(abs(value)*w,total) for w in weights]
    result=[a for a,b in shares]
    for i in sorted(range(len(weights)),key=lambda i:-shares[i][1])[:abs(value)-sum(result)]:result[i]+=1
    return [sign*x for x in result]
def discount_minor(value,percent):
    rate=Decimal(percent)
    if not 0<=rate<=100:raise ValueError("Invalid discount")
    return subtract_minor(value,percentage_minor(value,percent))
def tax_minor(value,percent):
    if Decimal(percent)<0:raise ValueError("Invalid tax")
    return percentage_minor(value,percent)
def inclusive_tax_minor(value,percent):
    if isinstance(percent,(float,bool)):raise TypeError("Use decimal rate")
    rate=Decimal(percent)
    if rate<0:raise ValueError("Invalid tax")
    return multiply_minor(value,rate/(100+rate))
def format_minor(value,currency,places=2):
    if not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha():raise ValueError("Invalid currency code")
    return f"{currency.upper()} {from_minor(value,places):.{places}f}"


@dataclass(frozen=True)
class Money:
    minor: int
    currency: str
    places: int=2

    def __post_init__(self):
        _int(self.minor)
        if type(self.places) is not int or not 0<=self.places<=8:raise ValueError("Invalid scale")
        if not isinstance(self.currency,str) or len(self.currency)!=3 or not self.currency.isascii() or not self.currency.isalpha():raise ValueError("Invalid currency")
        object.__setattr__(self,"currency",self.currency.upper())

    @classmethod
    def parse(cls,value,currency,places=2):
        return cls(to_minor(value,places),currency,places)

    def amount(self):
        return from_minor(self.minor,self.places)

    def _compatible(self,other):
        if not isinstance(other,Money) or (self.currency,self.places)!=(other.currency,other.places):
            raise ValueError("Incompatible monetary units")

    def plus(self,other):
        self._compatible(other)
        return Money(self.minor+other.minor,self.currency,self.places)

    def minus(self,other):
        self._compatible(other)
        return Money(self.minor-other.minor,self.currency,self.places)

    def negate(self):
        return Money(-self.minor,self.currency,self.places)

    def compare(self,other):
        self._compatible(other)
        return (self.minor>other.minor)-(self.minor<other.minor)

    def allocate(self,weights):
        return tuple(Money(v,self.currency,self.places) for v in allocate_minor(self.minor,weights))

    def rescale(self,places):
        return Money.parse(self.amount(),self.currency,places)

    def as_dict(self):
        return {"minor":self.minor,"currency":self.currency,"places":self.places}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={"minor","currency","places"}:
            raise ValueError("Invalid money document")
        return cls(**value)

    def split(self, parts):
        """Return equal minor-unit shares without losing the remainder."""
        return tuple(Money(v,self.currency,self.places) for v in split_minor(self.minor,parts))

    def percentage(self, percent):
        """Calculate a rounded percentage in the same currency and scale."""
        return Money(percentage_minor(self.minor,percent),self.currency,self.places)
