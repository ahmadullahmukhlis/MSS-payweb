from dataclasses import dataclass

@dataclass(frozen=True)
class ConsumerCheckpoint:
    consumer: str
    offset: int = 0
    def __post_init__(self):
        if not isinstance(self.consumer,str) or not self.consumer or len(self.consumer)>128 or type(self.offset) is not int or self.offset<0:
            raise ValueError("Invalid checkpoint")
    def advance(self, offset):
        if type(offset) is not int or offset<self.offset:
            raise ValueError("Checkpoint cannot move backward")
        return ConsumerCheckpoint(self.consumer,offset)
    def includes(self, offset):
        if type(offset) is not int or offset<1: raise ValueError("Invalid event offset")
        return offset<=self.offset

    def acknowledge(self,offset):
        if type(offset) is not int or offset<1:raise ValueError("Invalid event offset")
        if offset<=self.offset:return self
        if offset!=self.offset+1:raise ValueError("Event offset gap")
        return self.advance(offset)

    def as_dict(self):
        return {"consumer":self.consumer,"offset":self.offset}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={"consumer","offset"}:raise ValueError("Invalid checkpoint document")
        return cls(**value)
