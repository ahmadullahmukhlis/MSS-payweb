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

    def contains(self, offset):
        return type(offset) is int and self.first <= offset <= self.last

    def is_complete(self):
        return self.length == self.total

    def is_adjacent(self, other):
        self._compatible(other)
        return self.last + 1 == other.first or other.last + 1 == self.first

    def _compatible(self, other):
        if not isinstance(other, ByteContentRange) or self.total != other.total:
            raise ValueError("Incompatible representation ranges")

    def intersection(self, other):
        self._compatible(other)
        first, last = max(self.first, other.first), min(self.last, other.last)
        return ByteContentRange(first, last, self.total) if first <= last else None

    def union(self, other):
        self._compatible(other)
        if self.intersection(other) is None and not self.is_adjacent(other):
            raise ValueError("Disjoint ranges")
        return ByteContentRange(min(self.first, other.first), max(self.last, other.last), self.total)

    def split(self, offset):
        if type(offset) is not int or not self.first < offset <= self.last:
            raise ValueError("Split must be inside range")
        return ByteContentRange(self.first, offset - 1, self.total), ByteContentRange(offset, self.last, self.total)

    def missing_ranges(self):
        result = []
        if self.first:
            result.append(ByteContentRange(0, self.first - 1, self.total))
        if self.last + 1 < self.total:
            result.append(ByteContentRange(self.last + 1, self.total - 1, self.total))
        return tuple(result)

    def validate_length(self, length):
        if type(length) is not int or length != self.length:
            raise ValueError("Body length differs from content range")
        return self

    def extract(self, body):
        if not isinstance(body, bytes) or len(body) != self.total:
            raise ValueError("Expected complete byte representation")
        return body[self.first:self.last + 1]

    @classmethod
    def from_offset(cls, offset, length, total):
        if type(offset) is not int or type(length) is not int or length < 1:
            raise ValueError("Invalid range length")
        return cls(offset, offset + length - 1, total)
