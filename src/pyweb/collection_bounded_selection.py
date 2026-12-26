"""Bounded selection operations for eager and one-shot lazy collections."""
from dataclasses import dataclass
from heapq import heappush, heapreplace
from itertools import islice
from math import isfinite
from random import Random


def _limits(count, maximum):
    if type(count) is not int or not 0 <= count <= 10000:
        raise ValueError("Invalid selection count")
    if type(maximum) is not int or not 1 <= maximum <= 10000000:
        raise ValueError("Invalid input budget")


@dataclass
class _Entry:
    marker: object
    index: int
    item: object
    largest: bool

    def __lt__(self, other):
        if self.marker == other.marker:
            return self.index > other.index
        return self.marker < other.marker if self.largest else self.marker > other.marker


def ranked_items(items, count, *, key=None, largest=True, max_items=1000000):
    """Return stable best-first results in O(count) auxiliary space."""
    from .collections import _selector
    from .orm_tools import sync_call
    _limits(count, max_items)
    if type(largest) is not bool:
        raise ValueError("Invalid ranking direction")
    selector = _selector(key)
    if not count:
        return ()
    heap = []
    kind = None
    for index, item in enumerate(islice(items, max_items + 1)):
        if index >= max_items:
            raise ValueError("Selection input budget exceeded")
        marker = sync_call(selector, item)
        if type(marker) not in (int, float, str) or (
                type(marker) is float and not isfinite(marker)):
            raise ValueError("Expected finite numeric or text ranking key")
        current_kind = "text" if type(marker) is str else "numeric"
        if kind is not None and kind != current_kind:
            raise ValueError("Incompatible ranking keys")
        kind = current_kind
        entry = _Entry(marker, index, item, largest)
        if len(heap) < count:
            heappush(heap, entry)
        elif heap[0] < entry:
            heapreplace(heap, entry)
    return tuple(entry.item for entry in sorted(heap, reverse=True))


def reservoir_items(items, count, *, rng=None, max_items=1000000):
    """Sample uniformly without replacement, returning source order.

    A supplied random.Random supports reproducible tests, not cryptography.
    """
    _limits(count, max_items)
    if rng is not None and not isinstance(rng, Random):
        raise TypeError("Expected random.Random")
    if not count:
        return ()
    rng = Random() if rng is None else rng
    reservoir = []
    for index, item in enumerate(islice(items, max_items + 1)):
        if index >= max_items:
            raise ValueError("Selection input budget exceeded")
        if index < count:
            reservoir.append((index, item))
        else:
            slot = rng.randrange(index + 1)
            if slot < count:
                reservoir[slot] = (index, item)
    return tuple(item for _, item in sorted(reservoir, key=lambda pair: pair[0]))


def stratified_reservoir_items(items, count, *, group, rng=None, max_items=1000000,
                               max_groups=1000, max_selected=100000):
    """Uniform reservoir per group, returning sampled items in source order."""
    from .orm_tools import sync_call
    _limits(count,max_items)
    if not callable(group) or (rng is not None and not isinstance(rng,Random)):
        raise TypeError("Expected group callback and optional Random")
    if type(max_groups) is not int or not 1<=max_groups<=10000:
        raise ValueError("Invalid group budget")
    if type(max_selected) is not int or not 0<=max_selected<=1000000:
        raise ValueError("Invalid selection budget")
    if count*max_groups>max_selected:
        raise ValueError("Potential selection exceeds budget")
    rng=Random() if rng is None else rng
    reservoirs={}
    seen={}
    for index,item in enumerate(islice(items,max_items+1)):
        if index>=max_items:raise ValueError("Selection input budget exceeded")
        key=sync_call(group,item)
        if key not in reservoirs:
            if len(reservoirs)>=max_groups:raise ValueError("Group budget exceeded")
            reservoirs[key]=[]
            seen[key]=0
        sample=reservoirs[key]
        seen[key]+=1
        if len(sample)<count:
            sample.append((index,item))
        elif count:
            slot=rng.randrange(seen[key])
            if slot<count:sample[slot]=(index,item)
    return {key:tuple(item for _,item in sorted(sample,key=lambda row:row[0]))
            for key,sample in reservoirs.items()}
