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

    def is_zero(self):
        return self.minor==0

    def is_positive(self):
        return self.minor>0

    def is_negative(self):
        return self.minor<0

    def absolute(self):
        return Money(abs(self.minor),self.currency,self.places)

    def multiply(self, factor):
        return Money(multiply_minor(self.minor,factor),self.currency,self.places)

    def divide(self, divisor):
        if isinstance(divisor,(float,bool)): raise TypeError('Use a decimal divisor')
        divisor=Decimal(divisor)
        if not divisor.is_finite() or divisor==0: raise ValueError('Invalid divisor')
        # Integer arithmetic preserves exact half-even rounding.
        numerator,denominator=divisor.as_integer_ratio()
        n=self.minor*denominator
        sign=-1 if (n<0)!=(numerator<0) else 1
        q,rem=divmod(abs(n),abs(numerator))
        q+=int(rem*2>abs(numerator) or (rem*2==abs(numerator) and q%2==1))
        return Money(sign*q,self.currency,self.places)

    def discount(self, percent):
        if isinstance(percent,(float,bool)): raise TypeError('Use a decimal rate')
        return Money(discount_minor(self.minor,percent),self.currency,self.places)

    def tax(self, percent):
        if isinstance(percent,(float,bool)): raise TypeError('Use a decimal rate')
        return Money(tax_minor(self.minor,percent),self.currency,self.places)

    def inclusive_tax(self, percent):
        return Money(inclusive_tax_minor(self.minor,percent),self.currency,self.places)

    def format(self):
        return format_minor(self.minor,self.currency,self.places)

    def minimum(self,other):
        return self if self.compare(other)<=0 else other

    def maximum(self,other):
        return self if self.compare(other)>=0 else other

    def clamp(self,lower,upper):
        if lower.compare(upper)>0:
            raise ValueError("Reversed monetary bounds")
        return self.maximum(lower).minimum(upper)

    def within(self,lower,upper):
        if lower.compare(upper)>0:
            raise ValueError("Reversed monetary bounds")
        return self.compare(lower)>=0 and self.compare(upper)<=0

    def delta(self,other):
        return self.minus(other).absolute()

    def rescale_exact(self,places):
        if type(places) is not int or not 0<=places<=8:
            raise ValueError("Invalid scale")
        difference=places-self.places
        if difference>=0:
            return Money(self.minor*10**difference,self.currency,places)
        divisor=10**(-difference)
        if self.minor%divisor:
            raise ValueError("Rescaling would lose minor units")
        return Money(self.minor//divisor,self.currency,places)

    @classmethod
    def zero(cls,currency,places=2):
        return cls(0,currency,places)

    @classmethod
    def sum_all(cls,values,*,currency,places=2,maximum=10000):
        from itertools import islice
        if type(maximum) is not int or not 1<=maximum<=100000:
            raise ValueError("Invalid aggregate budget")
        rows=tuple(islice(values,maximum+1))
        if len(rows)>maximum:
            raise ValueError("Money aggregate exceeds budget")
        result=cls.zero(currency,places)
        for row in rows:
            result=result.plus(row)
        return result

    def round_increment(self,increment):
        if type(increment) is not int or increment<1:
            raise ValueError("Invalid rounding increment")
        q,rem=divmod(abs(self.minor),increment)
        q+=int(rem*2>increment or (rem*2==increment and q%2==1))
        return Money(q*increment*(-1 if self.minor<0 else 1),self.currency,self.places)

    def ratio(self,other):
        from fractions import Fraction
        self._compatible(other)
        if not other.minor:
            raise ValueError("Zero denominator")
        return Fraction(self.minor,other.minor)

    def greater_than(self,other):
        return self.compare(other)>0

    def less_than(self,other):
        return self.compare(other)<0

    def same_unit(self,other):
        return isinstance(other,Money) and (self.currency,self.places)==(other.currency,other.places)

    def with_minor(self,value):
        return Money(value,self.currency,self.places)

    def add_tax(self,percent):
        return self.plus(self.tax(percent))

    def subtract_discount(self,percent):
        return self.discount(percent)

    def allocate_named(self,weights):
        if not isinstance(weights,dict) or not 1<=len(weights)<=10000 or any(not isinstance(k,str) or not k for k in weights): raise ValueError("Invalid allocation")
        return dict(zip(weights,self.allocate(list(weights.values()))))

    def reconcile(self,parts):
        if not isinstance(parts,(list,tuple)) or len(parts)>10000: raise ValueError("Invalid parts")
        for part in parts: self._compatible(part)
        return self.with_minor(self.minor-sum(p.minor for p in parts))

    def require_balanced(self,parts):
        if not self.reconcile(parts).is_zero(): raise ValueError("Unbalanced amounts")
        return self

    def remaining_after(self,paid):
        self._compatible(paid)
        if self.minor<0 or paid.minor<0 or paid.minor>self.minor: raise ValueError("Invalid payment")
        return self.minus(paid)
