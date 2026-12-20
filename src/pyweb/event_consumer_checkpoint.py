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
