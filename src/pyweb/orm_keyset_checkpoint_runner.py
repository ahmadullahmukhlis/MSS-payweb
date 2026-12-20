"""Process bounded pages and persist a caller-managed watermark after each success."""
from dataclasses import dataclass
from sqlalchemy import inspect
from .orm_keyset_batches import batches

@dataclass(frozen=True)
class CheckpointResult:
    processed: int
    pages: int
    last_key: object

def run_checkpointed(model,session,handler,checkpoint,*,after=None,size=100,max_pages=10,predicates=()):
    if not callable(handler) or not callable(checkpoint) or type(size) is not int or not 1<=size<=1000 or type(max_pages) is not int or not 1<=max_pages<=1000:
        raise ValueError("Invalid checkpoint runner")
    mapper=inspect(model)
    if len(mapper.primary_key)!=1:
        raise ValueError("Single primary key required")
    attr=mapper.get_property_by_column(mapper.primary_key[0]).key
    processed=pages=0
    last=after
    source=batches(model,session,size=size,after=after,predicates=predicates)
    for _ in range(max_pages):
        try: rows=next(source)
        except StopIteration: break
        key=getattr(rows[-1],attr)
        handler(tuple(rows))
        checkpoint(key)
        last=key
        processed+=len(rows)
        pages+=1
    return CheckpointResult(processed,pages,last)
