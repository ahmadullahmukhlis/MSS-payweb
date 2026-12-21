from dataclasses import dataclass

@dataclass(frozen=True)
class CacheControlPolicy:
    max_age: int | None = None
    private: bool = True
    no_store: bool = False
    must_revalidate: bool = False

    def __post_init__(self):
        if self.max_age is not None and (type(self.max_age) is not int or not 0 <= self.max_age <= 31536000):
            raise ValueError("Invalid max_age")

    def header(self) -> str:
        if self.no_store:
            return "no-store"
        directives = ["private" if self.private else "public"]
        if self.max_age is not None:
            directives.append(f"max-age={self.max_age}")
        if self.must_revalidate:
            directives.append("must-revalidate")
        return ", ".join(directives)

    def with_age(self,seconds):
        from dataclasses import replace
        return replace(self,max_age=seconds)

    def public(self):
        from dataclasses import replace
        return replace(self,private=False)

    def without_storage(self):
        from dataclasses import replace
        return replace(self,no_store=True)

    def revalidate(self,enabled=True):
        from dataclasses import replace
        if type(enabled) is not bool: raise ValueError('Invalid revalidation flag')
        return replace(self,must_revalidate=enabled)

    def allows_storage(self,*,shared=False):
        if type(shared) is not bool: raise ValueError('Invalid cache type')
        return not self.no_store and not (shared and self.private)

    def fresh(self,age,*,shared=False):
        if type(age) is not int or age<0: raise ValueError('Invalid age')
        return self.allows_storage(shared=shared) and self.max_age is not None and age<self.max_age

    def remaining(self,age):
        if type(age) is not int or age<0: raise ValueError('Invalid age')
        return None if self.max_age is None else max(0,self.max_age-age)

    def apply(self,response):
        response.headers['Cache-Control']=self.header()
        return response

    def as_dict(self):
        return {'max_age':self.max_age,'private':self.private,'no_store':self.no_store,'must_revalidate':self.must_revalidate}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'max_age','private','no_store','must_revalidate'} or any(type(value[k]) is not bool for k in ('private','no_store','must_revalidate')): raise ValueError('Invalid cache document')
        return cls(**value)
