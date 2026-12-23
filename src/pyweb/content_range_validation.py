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

def range_inventory(ranges,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid maximum")
    rows=tuple(islice(ranges,maximum+1))
    if not rows or len(rows)>maximum or any(not isinstance(r,ByteContentRange) or r.total!=rows[0].total for r in rows): raise ValueError("Invalid inventory")
    return tuple(sorted(rows,key=lambda r:r.first))

def range_coalesce(ranges):
    result=[]
    for row in range_inventory(ranges):
        if result and row.first<=result[-1].last+1: result[-1]=result[-1].union(row)
        else: result.append(row)
    return tuple(result)

def range_gaps(ranges):
    rows=range_coalesce(ranges);start=0;result=[]
    for row in rows:
        if start<row.first: result.append(ByteContentRange(start,row.first-1,row.total))
        start=row.last+1
    if start<rows[0].total: result.append(ByteContentRange(start,rows[0].total-1,rows[0].total))
    return tuple(result)

def range_covered_bytes(ranges):
    return sum(r.length for r in range_coalesce(ranges))

def range_coverage(ranges):
    rows=range_inventory(ranges)
    return range_covered_bytes(rows)/rows[0].total

def range_chunks(total,size,*,maximum=10000):
    if any(type(v) is not int or v<1 for v in (total,size,maximum)) or maximum>100000 or (total+size-1)//size>maximum: raise ValueError("Invalid chunk plan")
    return tuple(ByteContentRange(i,min(i+size,total)-1,total) for i in range(0,total,size))

def range_validate_parts(parts,*,maximum_bytes=10485760):
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=104857600 or not isinstance(parts,(list,tuple)) or not 1<=len(parts)<=10000: raise ValueError("Invalid parts")
    if any(not isinstance(p,(tuple,list)) or len(p)!=2 or not isinstance(p[0],ByteContentRange) or not isinstance(p[1],bytes) for p in parts): raise ValueError("Invalid part")
    rows=sorted(parts,key=lambda p:p[0].first);ranges=range_inventory([p[0] for p in rows],maximum=10000)
    if ranges[0].total>maximum_bytes: raise ValueError("Byte budget exceeded")
    for r,body in rows: r.validate_length(len(body))
    if any(a.last>=b.first for a,b in zip(ranges,ranges[1:])): raise ValueError("Overlapping parts")
    return tuple(rows)

def range_assemble(parts,**options):
    rows=range_validate_parts(parts,**options)
    if range_gaps([r for r,_ in rows]): raise ValueError("Incomplete representation")
    return b"".join(body for _,body in rows)

def range_assemble_digest(parts,digest,**options):
    import hashlib,hmac
    body=range_assemble(parts,**options)
    if not isinstance(digest,str) or not hmac.compare_digest(hashlib.sha256(body).hexdigest(),digest): raise ValueError("Digest mismatch")
    return body

def range_resume_plan(ranges,*,chunk_size):
    if type(chunk_size) is not int or chunk_size<1: raise ValueError("Invalid chunk size")
    gaps=range_gaps(ranges)
    if sum((r.length+chunk_size-1)//chunk_size for r in gaps)>10000: raise ValueError("Too many chunks")
    return tuple(ByteContentRange(i,min(i+chunk_size-1,r.last),r.total) for r in gaps for i in range(r.first,r.last+1,chunk_size))

def merge_ranges(ranges):
    rows=range_inventory(ranges);result=[]
    for row in rows:
        if result and row.first<=result[-1].last+1:result[-1]=result[-1].union(row)
        else:result.append(row)
    return tuple(result)

def range_report(ranges):
    rows=range_inventory(ranges);covered=range_covered_bytes(rows);total=rows[0].total
    return {'total':total,'covered':covered,'missing':total-covered,'complete':covered==total}

def require_disjoint(ranges):
    rows=range_inventory(ranges)
    if any(left.last>=right.first for left,right in zip(rows,rows[1:])):raise ValueError('Overlapping ranges')
    return rows

def require_complete_ranges(ranges):
    rows=require_disjoint(ranges)
    if range_gaps(rows):raise ValueError('Incomplete representation')
    return rows

def plan_ranges(total,chunk_size,*,maximum=1000):
    if any(type(v) is not int for v in (total,chunk_size,maximum)) or not 1<=total<2**63 or chunk_size<1 or not 1<=maximum<=10000:raise ValueError('Invalid range plan')
    if (total+chunk_size-1)//chunk_size>maximum:raise ValueError('Range count exceeds budget')
    return tuple(ByteContentRange(i,min(total-1,i+chunk_size-1),total) for i in range(0,total,chunk_size))

def assemble_ranges(parts,*,maximum=16777216):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=67108864:raise ValueError('Invalid output budget')
    rows=tuple(islice(parts,1001))
    if not 1<=len(rows)<=1000 or any(not isinstance(p,(list,tuple)) or len(p)!=2 or not isinstance(p[0],ByteContentRange) or not isinstance(p[1],bytes) or len(p[1])!=p[0].length for p in rows):raise ValueError('Invalid parts')
    ordered=require_complete_ranges(p[0] for p in rows)
    if ordered[0].total>maximum:raise ValueError('Output exceeds budget')
    return b''.join(data for _,data in sorted(rows,key=lambda p:p[0].first))

def verified_assembly(parts,expected,*,maximum=16777216):
    import hashlib,hmac
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected):raise ValueError('Invalid digest')
    body=assemble_ranges(parts,maximum=maximum)
    if not hmac.compare_digest(hashlib.sha256(body).hexdigest(),expected):raise ValueError('Representation digest mismatch')
    return body
