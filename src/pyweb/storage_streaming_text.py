"""Stream UTF-8 records without loading the entire object into memory."""
from dataclasses import dataclass
from .orm_tools import sync_call


@dataclass(frozen=True)
class TextStreamPolicy:
    max_bytes: int = 16777216
    max_line_bytes: int = 65536
    max_lines: int = 100000
    chunk_size: int = 8192

    def __post_init__(self):
        for value, maximum in ((self.max_bytes, 1073741824),
                               (self.max_line_bytes, 1048576),
                               (self.max_lines, 1000000),
                               (self.chunk_size, 1048576)):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError("Invalid text stream budget")
        if self.max_line_bytes > self.max_bytes:
            raise ValueError("Line budget exceeds stream budget")


class StreamingTextDisk:
    """LF/CRLF records; a final unterminated record is accepted."""
    def __init__(self, disk, *, policy=None):
        if any(not callable(getattr(disk, name, None)) for name in ("open_read", "put_stream")):
            raise TypeError("Streaming storage required")
        self.disk = disk
        self.policy = TextStreamPolicy() if policy is None else policy
        if not isinstance(self.policy, TextStreamPolicy):
            raise TypeError("Expected text stream policy")

    def iter_lines(self, name):
        p = self.policy
        pending = bytearray()
        total = count = 0
        with self.disk.open_read(name) as stream:
            while True:
                raw = stream.read(p.chunk_size)
                if not isinstance(raw, bytes) or len(raw) > p.chunk_size:
                    raise ValueError("Invalid stream chunk")
                if not raw:
                    break
                total += len(raw)
                if total > p.max_bytes:
                    raise ValueError("Text exceeds byte budget")
                parts = raw.split(b"\n")
                for index, part in enumerate(parts):
                    pending.extend(part)
                    if len(pending) > p.max_line_bytes:
                        raise ValueError("Line exceeds byte budget")
                    if index == len(parts) - 1:
                        break
                    count += 1
                    if count > p.max_lines:
                        raise ValueError("Line count exceeds budget")
                    line = bytes(pending)
                    pending.clear()
                    if line.endswith(b"\r"):
                        line = line[:-1]
                    yield line.decode("utf-8", errors="strict")
            if pending:
                if count >= p.max_lines:
                    raise ValueError("Line count exceeds budget")
                yield bytes(pending).decode("utf-8", errors="strict")

    def iter_numbered(self, name):
        from contextlib import closing
        with closing(self.iter_lines(name)) as rows:
            yield from enumerate(rows, 1)

    def iter_batches(self, name, *, size=100):
        from contextlib import closing
        if type(size) is not int or not 1 <= size <= 1000:
            raise ValueError("Invalid batch size")
        batch = []
        with closing(self.iter_lines(name)) as rows:
            for line in rows:
                batch.append(line)
                if len(batch) == size:
                    yield tuple(batch)
                    batch.clear()
            if batch:
                yield tuple(batch)

    def count(self, name):
        return sum(1 for _ in self.iter_lines(name))

    def find(self, name, needle, *, maximum=100):
        from contextlib import closing
        if not isinstance(needle, str) or not needle or len(needle) > 4096:
            raise ValueError("Invalid search text")
        if type(maximum) is not int or not 1 <= maximum <= 1000:
            raise ValueError("Invalid result budget")
        found = []
        with closing(self.iter_numbered(name)) as rows:
            for number, line in rows:
                if needle in line and len(found) < maximum:
                    found.append((number, line))
        return tuple(found)

    def transform_to(self, source, destination, transform, *, overwrite=False):
        from contextlib import closing
        if not callable(transform) or type(overwrite) is not bool or source == destination:
            raise ValueError("Invalid transformation")
        p = self.policy
        def chunks():
            with closing(self.iter_lines(source)) as rows:
                for line in rows:
                    value = sync_call(transform, line)
                    if value is None:
                        continue
                    if not isinstance(value, str) or "\n" in value or "\r" in value:
                        raise ValueError("Expected one output record")
                    if len(value) > p.max_line_bytes:
                        raise ValueError("Output line exceeds budget")
                    encoded = value.encode("utf-8")
                    if len(encoded) > p.max_line_bytes:
                        raise ValueError("Output line exceeds budget")
                    yield encoded + b"\n"
        with closing(chunks()) as output:
            return self.disk.put_stream(destination, output, max_bytes=p.max_bytes,
                                        overwrite=overwrite)

    def filter_to(self, source, destination, predicate, *, overwrite=False):
        if not callable(predicate):
            raise TypeError("Expected predicate")
        def transform(line):
            result = sync_call(predicate, line)
            if type(result) is not bool:
                raise TypeError("Expected boolean predicate")
            return line if result else None
        return self.transform_to(source, destination, transform, overwrite=overwrite)


    def line_at(self,name,index):
        from contextlib import closing
        if type(index) is not int or index<1:raise ValueError("Invalid line number")
        with closing(self.iter_numbered(name)) as rows:
            for number,line in rows:
                if number==index:return line
        raise IndexError("Line unavailable")

    def head(self,name,count):
        from contextlib import closing
        from itertools import islice
        if type(count) is not int or not 0<=count<=1000:raise ValueError("Invalid line count")
        with closing(self.iter_lines(name)) as rows:
            return tuple(islice(rows,count))

    def tail(self,name,count):
        from collections import deque
        if type(count) is not int or not 0<=count<=1000:raise ValueError("Invalid line count")
        return tuple(deque(self.iter_lines(name),maxlen=count))

    def window(self,name,start,count):
        from contextlib import closing
        from itertools import islice
        if type(start) is not int or start<1 or type(count) is not int or not 0<=count<=1000:
            raise ValueError("Invalid record window")
        if count==0:return ()
        with closing(self.iter_lines(name)) as rows:
            return tuple(islice(rows,start-1,start-1+count))

    def first_matching(self,name,predicate):
        from contextlib import closing
        if not callable(predicate):raise TypeError("Expected predicate")
        with closing(self.iter_numbered(name)) as rows:
            for index,line in rows:
                result=sync_call(predicate,line)
                if type(result) is not bool:raise TypeError("Expected boolean predicate")
                if result:return index,line
        return None

    def count_matching(self,name,predicate):
        from contextlib import closing
        if not callable(predicate):raise TypeError("Expected predicate")
        total=0
        with closing(self.iter_lines(name)) as rows:
            for line in rows:
                result=sync_call(predicate,line)
                if type(result) is not bool:raise TypeError("Expected boolean predicate")
                total+=int(result)
        return total

    def statistics(self,name):
        """Count decoded records and their UTF-8 payload bytes (excluding separators)."""
        lines=characters=payload_bytes=longest=0
        for line in self.iter_lines(name):
            length=len(line.encode("utf-8"))
            lines+=1
            characters+=len(line)
            payload_bytes+=length
            longest=max(longest,length)
        return {"lines":lines,"characters":characters,"payload_bytes":payload_bytes,
                "longest_line_bytes":longest}

    def map_to(self,source,destination,callback,*,overwrite=False):
        if not callable(callback):raise TypeError("Expected transformation")
        def checked(line):
            result=sync_call(callback,line)
            if not isinstance(result,str):raise TypeError("Expected text")
            return result
        return self.transform_to(source,destination,checked,overwrite=overwrite)

    def unique_to(self,source,destination,*,maximum_keys=10000,overwrite=False):
        if type(maximum_keys) is not int or not 1<=maximum_keys<=100000:
            raise ValueError("Invalid distinct budget")
        seen=set()
        def unique(line):
            if line in seen:return None
            if len(seen)>=maximum_keys:raise ValueError("Distinct line budget exceeded")
            seen.add(line)
            return line
        return self.transform_to(source,destination,unique,overwrite=overwrite)

    def reject_to(self,source,destination,predicate,*,overwrite=False):
        if not callable(predicate):raise TypeError("Expected predicate")
        def inverse(line):
            result=sync_call(predicate,line)
            if type(result) is not bool:raise TypeError("Expected boolean predicate")
            return not result
        return self.filter_to(source,destination,inverse,overwrite=overwrite)
