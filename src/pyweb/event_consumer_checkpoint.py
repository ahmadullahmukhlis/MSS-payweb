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

    def next_offset(self):
        return self.offset+1

    def acknowledge_many(self,offsets):
        if not isinstance(offsets,(list,tuple)) or len(offsets)>10000: raise ValueError('Invalid offset batch')
        result=self
        for offset in offsets: result=result.acknowledge(offset)
        return result

    def pending_offsets(self,through,*,limit=1000):
        if type(through) is not int or through<0 or type(limit) is not int or not 1<=limit<=10000: raise ValueError('Invalid range')
        return tuple(range(self.offset+1,min(through,self.offset+limit)+1))

    def lag(self,latest):
        if type(latest) is not int or latest<self.offset: raise ValueError('Invalid latest offset')
        return latest-self.offset

    def caught_up(self,latest):
        return self.lag(latest)==0

    def merge(self,other):
        if not isinstance(other,ConsumerCheckpoint) or other.consumer!=self.consumer: raise ValueError('Different consumer')
        return self.advance(max(self.offset,other.offset))

    def compare(self,other):
        if not isinstance(other,ConsumerCheckpoint) or other.consumer!=self.consumer: raise ValueError('Different consumer')
        return (self.offset>other.offset)-(self.offset<other.offset)

    def acknowledge_range(self,first,last):
        if type(first) is not int or type(last) is not int or not 1<=first<=last or first>self.offset+1: raise ValueError('Invalid offset range')
        return self.advance(max(self.offset,last))

    def to_json(self):
        import json
        return json.dumps(self.as_dict(),separators=(',',':'))

    @classmethod
    def from_json(cls,raw):
        from .json_serialization import load_object
        return cls.from_dict(load_object(raw,max_bytes=4096))
