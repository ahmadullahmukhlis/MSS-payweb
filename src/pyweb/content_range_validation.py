import re
from dataclasses import dataclass

@dataclass(frozen=True)
class ByteContentRange:
    first: int
    last: int
    total: int

    def __post_init__(self):
        if any(type(x) is not int for x in (self.first, self.last, self.total)) or not 0 <= self.first <= self.last < self.total:
            raise ValueError("Invalid content range")

    @property
    def length(self):
        return self.last - self.first + 1

    def header(self):
        return f"bytes {self.first}-{self.last}/{self.total}"

    @classmethod
    def parse(cls, value):
        if not isinstance(value, str) or len(value) > 100:
            raise ValueError("Invalid content range")
        match = re.fullmatch(r"bytes ([0-9]+)-([0-9]+)/([0-9]+)", value)
        if match is None:
            raise ValueError("Invalid content range")
        return cls(*map(int, match.groups()))
