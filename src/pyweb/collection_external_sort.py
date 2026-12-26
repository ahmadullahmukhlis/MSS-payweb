"""External sorting of JSON-compatible records in an application-owned scratch area.

Temporary data is not encrypted; use a dedicated protected scratch filesystem.
Use the context manager to ensure cleanup even when consuming only a few rows.
"""
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from math import isfinite
from heapq import merge
from itertools import islice
from .storage_atomic_json_document import document_bytes, document_decode
from .orm_tools import sync_call


@dataclass(frozen=True)
class _Order:
    key: object
    position: int
    descending: bool

    def __lt__(self, other):
        if self.key==other.key:
            return self.position<other.position
        return self.key>other.key if self.descending else self.key<other.key


@contextmanager
def external_sort(items, *, key=None, descending=False, chunk_size=1000,
                  max_items=1000000, max_record_bytes=65536,
                  max_spill_bytes=268435456, max_runs=128, scratch=None):
    from .collections import _selector
    for value,upper in ((chunk_size,10000),(max_items,10000000),
                        (max_record_bytes,1048576),(max_spill_bytes,1073741824),
                        (max_runs,256)):
        if type(value) is not int or not 1<=value<=upper:
            raise ValueError("Invalid sort budget")
    if type(descending) is not bool:
        raise ValueError("Invalid sort direction")
    selector=_selector(key)
    kind=None
    runs=[]
    total=0
    batch=[]
    memory=0
    memory_limit=min(max_spill_bytes,16777216)
    iterator=iter(items)
    with TemporaryDirectory(prefix="pyweb-sort-",dir=scratch) as directory:
        def flush():
            nonlocal memory,total
            if not batch:
                return
            if len(runs)>=max_runs:
                raise ValueError("Sort run budget exceeded")
            path=Path(directory)/str(len(runs))
            batch.sort(key=lambda row:row[0])
            with path.open("xb") as stream:
                for _,raw in batch:
                    total+=len(raw)+1
                    if total>max_spill_bytes:
                        raise ValueError("Sort spill budget exceeded")
                    stream.write(raw+b"\n")
            runs.append(path)
            batch.clear()
            memory=0
        try:
            for index,item in enumerate(islice(iterator,max_items+1)):
                if index>=max_items:
                    raise ValueError("Sort input budget exceeded")
                marker=sync_call(selector,item)
                if type(marker) not in (int,float,str) or type(marker) is float and not isfinite(marker):
                    raise ValueError("Expected finite numeric or text sort key")
                selected="text" if type(marker) is str else "numeric"
                if kind is not None and kind!=selected:
                    raise ValueError("Mixed sort key types")
                kind=selected
                raw=document_bytes([marker,index,item],maximum=max_record_bytes)
                if len(raw)+1>memory_limit:
                    raise ValueError("Sort record exceeds memory budget")
                if batch and (len(batch)>=chunk_size or memory+len(raw)+1>memory_limit):
                    flush()
                batch.append((_Order(marker,index,descending),raw))
                memory+=len(raw)+1
            flush()
        finally:
            close=getattr(iterator,"close",None)
            if callable(close):
                close()
        def read(stream):
            for raw in iter(lambda:stream.readline(max_record_bytes+2),b""):
                if not raw.endswith(b"\n") or len(raw)>max_record_bytes+1:
                    raise ValueError("Invalid sort run record")
                marker,index,value=document_decode(raw[:-1],maximum=max_record_bytes)
                yield _Order(marker,index,descending),value
        with ExitStack() as stack:
            streams=[stack.enter_context(path.open("rb")) for path in runs]
            ordered=merge(*(read(stream) for stream in streams),key=lambda row:row[0])
            output=(value for _,value in ordered)
            try:
                yield output
            finally:
                output.close()


def external_sorted_page(items,*,page=1,per_page=50,**options):
    """Return one stable sorted page and exact count using scratch-backed sorting.

    Only one page is retained in memory; all records are counted.
    """
    if type(page) is not int or not 1<=page<=10000000 or type(per_page) is not int or not 1<=per_page<=1000:
        raise ValueError("Invalid page")
    start=(page-1)*per_page
    rows=[]
    count=0
    with external_sort(items,**options) as ordered:
        for index,value in enumerate(ordered):
            count=index+1
            if start<=index<start+per_page:rows.append(value)
    last=(count+per_page-1)//per_page
    return {"items":rows,"total":count,"page":page,"per_page":per_page,
            "last_page":last,"has_next":page<last,"has_previous":page>1 and count>0}
