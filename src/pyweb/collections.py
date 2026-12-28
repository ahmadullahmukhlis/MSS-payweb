"""Fluent Python collections inspired by Laravel, with explicit Python semantics."""
from collections.abc import Mapping
from itertools import chain, islice
from functools import reduce
from statistics import mean, median


def data_get(value,key,default=None):
    """Read mapping keys or nonnegative sequence indices; no attribute execution."""
    if key is None:
        return value
    parts=key.split('.') if isinstance(key,str) else tuple(key)
    for part in parts:
        if isinstance(value,Mapping):
            if part not in value:return default
            value=value[part]
        elif isinstance(value,(list,tuple)):
            if isinstance(part,str) and part.isascii() and part.isdecimal() and len(part)<=18:
                part=int(part)
            if type(part) is not int or not 0<=part<len(value):return default
            value=value[part]
        else:return default
    return value


def _selector(key):
    if key is None:return lambda value:value
    if callable(key):return key
    if isinstance(key,str):return lambda value:data_get(value,key)
    raise TypeError('Expected callable or dot path')


def _count(n,*,positive=False):
    if type(n) is not int or n<(1 if positive else 0):raise ValueError('Invalid count')
    return n


class Collection:
    """Eager immutable-style sequence wrapper; contained objects are not copied."""
    def __init__(self,items=()):
        self._items=tuple(items)

    def __iter__(self):return iter(self._items)
    def __len__(self):return len(self._items)
    def __getitem__(self,index):
        value=self._items[index]
        return Collection(value) if isinstance(index,slice) else value
    def __repr__(self):return f'Collection({self.all()!r})'
    def all(self):return list(self._items)
    def count(self):return len(self)
    def is_empty(self):return not self._items
    def pipe(self,callback):
        """Return the callback result, passing this collection as its argument."""
        return callback(self)

    def tap(self,callback):
        callback(self)
        return self

    def each(self,callback):
        for item in self:
            if callback(item) is False:break
        return self

    def map(self,callback):return Collection(map(callback,self))
    def filter(self,callback=bool):return Collection(filter(callback,self))
    def reject(self,callback):return self.filter(lambda value:not callback(value))
    def partition_by(self,callback):
        if not callable(callback):raise TypeError('Expected callback')
        yes,no=[],[]
        for value in self:
            (yes if callback(value) else no).append(value)
        return Collection((Collection(yes),Collection(no)))
    def flat_map(self,callback):return Collection(chain.from_iterable(map(callback,self)))
    def pluck(self,key):return self.map(_selector(key))
    def where(self,key,value):
        missing=object()
        return self.filter(lambda item:data_get(item,key,missing)==value)
    def where_in(self,key,values):
        """Select items whose present field matches a value with the same type."""
        choices=tuple(values);missing=object()
        def matches(item):
            value=data_get(item,key,missing)
            return value is not missing and any(type(value) is type(candidate) and value==candidate for candidate in choices)
        return self.filter(matches)

    def where_not_in(self,key,values):
        choices=tuple(values);missing=object()
        def matches(item):
            value=data_get(item,key,missing)
            return value is not missing and not any(type(value) is type(candidate) and value==candidate for candidate in choices)
        return self.filter(matches)

    def only_fields(self,keys):
        """Project each mapping to explicitly requested existing keys."""
        if not isinstance(keys,(list,tuple)) or any(not isinstance(key,str) for key in keys):
            raise ValueError("Expected field names")
        selected=tuple(dict.fromkeys(keys))
        def project(item):
            if not isinstance(item,Mapping):raise TypeError("Expected mapping item")
            return {key:item[key] for key in selected if key in item}
        return self.map(project)

    def except_fields(self,keys):
        if not isinstance(keys,(list,tuple)) or any(not isinstance(key,str) for key in keys):
            raise ValueError("Expected field names")
        excluded=set(keys)
        def project(item):
            if not isinstance(item,Mapping):raise TypeError("Expected mapping item")
            return {key:value for key,value in item.items() if key not in excluded}
        return self.map(project)

    def first(self,callback=None,default=None):
        return next((item for item in self if callback is None or callback(item)),default)
    def last(self,callback=None,default=None):
        return next((item for item in reversed(self._items) if callback is None or callback(item)),default)
    def first_or_fail(self, callback=None):
        missing = object()
        value = self.first(callback, default=missing)
        if value is missing:
            raise LookupError('No matching collection item')
        return value

    def sole(self, callback=None):
        matches = (item for item in self if callback is None or callback(item))
        missing = object()
        first = next(matches, missing)
        if first is missing:
            raise LookupError('No matching collection item')
        if next(matches, missing) is not missing:
            raise ValueError('Multiple matching collection items')
        return first

    def sole_value(self,key,callback=None):
        """Project a selected field only when exactly one item matches."""
        return _selector(key)(self.sole(callback))

    def sliding(self, size, step=1):
        size = _count(size, positive=True)
        step = _count(step, positive=True)
        return Collection(Collection(self._items[i:i + size])
                          for i in range(0, len(self) - size + 1, step))

    def median(self, key=None):
        return median(map(_selector(key), self)) if self._items else None

    def zip(self, *sources, strict=False):
        return Collection(zip(self, *sources, strict=strict))

    def cross_join(self,*sources,max_items=10000):
        """Return ordered Cartesian tuples with an explicit output budget."""
        from itertools import product
        if type(max_items) is not int or not 1<=max_items<=100000:raise ValueError("Invalid product budget")
        if len(sources)>16:raise ValueError("Too many product sources")
        pools=[self._items]
        for source in sources:
            pool=tuple(islice(source,max_items+1))
            if len(pool)>max_items:raise ValueError("Product budget exceeded")
            pools.append(pool)
        if any(not pool for pool in pools):return Collection()
        total=1
        for pool in pools:
            total*=len(pool)
            if total>max_items:raise ValueError("Product budget exceeded")
        return Collection(product(*pools))

    def map_spread(self,callback):
        """Invoke a callback with each sequence item's positional elements."""
        if not callable(callback):raise TypeError("Expected callback")
        def apply(item):
            if not isinstance(item,(list,tuple)):raise TypeError("Expected sequence item")
            return callback(*item)
        return self.map(apply)

    def pad(self,size,value=None):
        """Pad to an absolute size, on the left for negative sizes."""
        if type(size) is not int:raise ValueError("Invalid pad size")
        missing=max(0,abs(size)-len(self))
        padding=(value,)*missing
        return Collection(padding+self._items if size<0 else self._items+padding)

    def contains(self,value):return value in self._items
    def every(self,callback):return all(map(callback,self))
    def some(self,callback):return any(map(callback,self))
    def take(self,n):return Collection(self._items[:_count(n)])
    def skip(self,n):return Collection(self._items[_count(n):])

    def slice(self,offset,length=None):
        """Select a positional range, accepting negative starting offsets."""
        if type(offset) is not int or (length is not None and (type(length) is not int or length<0)):
            raise ValueError("Invalid slice")
        start=min(len(self),offset) if offset>=0 else max(0,len(self)+offset)
        end=None if length is None else start+length
        return Collection(self._items[start:end])
    def take_while(self,callback):
        from itertools import takewhile
        return Collection(takewhile(callback,self))
    def skip_while(self,callback):
        from itertools import dropwhile
        return Collection(dropwhile(callback,self))
    def chunk(self,size):
        size=_count(size,positive=True)
        return Collection(Collection(self._items[i:i+size]) for i in range(0,len(self),size))
    def chunk_while(self,callback):
        """Group consecutive items while callback(item, current_chunk) accepts them."""
        if not callable(callback):raise TypeError("Expected callback")
        groups=[];current=[]
        for item in self:
            if current and not callback(item,Collection(current)):
                groups.append(Collection(current));current=[]
            current.append(item)
        if current:groups.append(Collection(current))
        return Collection(groups)

    def split(self,groups):
        """Split into up to groups balanced, ordered, nonempty chunks."""
        groups=_count(groups,positive=True)
        if not self._items:return Collection()
        groups=min(groups,len(self))
        size,extra=divmod(len(self),groups)
        result=[];start=0
        for i in range(groups):
            end=start+size+(i<extra)
            result.append(Collection(self._items[start:end]));start=end
        return Collection(result)

    def concat(self,items):return Collection(chain(self,items))
    def reverse(self):return Collection(reversed(self._items))
    def sort_by(self,key=None,*,descending=False):return Collection(sorted(self,key=_selector(key),reverse=descending))
    def unique(self,key=None):
        select=_selector(key);seen=set();result=[]
        for item in self:
            marker=select(item)
            if marker not in seen:
                seen.add(marker);result.append(item)
        return Collection(result)
    def count_by(self,key=None):
        """Count hashable selected values in first-seen order."""
        select=_selector(key);counts={}
        for item in self:
            marker=select(item)
            counts[marker]=counts.get(marker,0)+1
        return counts

    def diff(self,items,*,key=None):
        """Keep items whose selected value is absent from the comparison iterable."""
        select=_selector(key)
        excluded={select(item) for item in items}
        return self.filter(lambda item:select(item) not in excluded)

    def intersect(self,items,*,key=None):
        select=_selector(key)
        included={select(item) for item in items}
        return self.filter(lambda item:select(item) in included)

    def duplicates(self,key=None):
        select=_selector(key);seen=set();result=[]
        for item in self:
            marker=select(item)
            if marker in seen:result.append(item)
            else:seen.add(marker)
        return Collection(result)

    def group_by(self,key):
        select=_selector(key);groups={}
        for item in self:groups.setdefault(select(item),[]).append(item)
        return {key:Collection(items) for key,items in groups.items()}
    def map_to_groups(self,callback):
        """Group callback-produced mappings without replacing repeated keys."""
        groups={}
        for item in self:
            values=callback(item)
            if not isinstance(values,Mapping):raise TypeError("Expected mapping result")
            for key,value in values.items():groups.setdefault(key,[]).append(value)
        return {key:Collection(values) for key,values in groups.items()}

    def map_with_keys(self,callback):
        """Combine mappings returned by a callback in source order."""
        result={}
        for item in self:
            values=callback(item)
            if not isinstance(values,Mapping):raise TypeError("Expected mapping result")
            result.update(values)
        return result

    def key_by(self,key):
        select=_selector(key)
        return {select(item):item for item in self}
    def partition(self,callback):
        yes=[];no=[]
        for item in self:(yes if callback(item) else no).append(item)
        return Collection(yes),Collection(no)
    def reduce_spread(self,callback,*initial):
        """Reduce items into a fixed number of accumulator values."""
        if not initial:raise ValueError("Expected at least one accumulator")
        state=tuple(initial)
        for item in self:
            result=callback(*state,item)
            if not isinstance(result,(list,tuple)) or len(result)!=len(state):
                raise ValueError("Reduction must preserve accumulator arity")
            state=tuple(result)
        return state

    def reduce(self,callback,initial):return reduce(callback,self,initial)
    def join(self,separator="",final_separator=None,*,key=None):
        """Join selected strings with an optional final conjunction."""
        if not isinstance(separator,str) or (final_separator is not None and not isinstance(final_separator,str)):
            raise TypeError("Expected string separators")
        values=list(map(_selector(key),self))
        if any(not isinstance(value,str) for value in values):raise TypeError("Expected string values")
        if final_separator is None or len(values)<2:return separator.join(values)
        return separator.join(values[:-1])+final_separator+values[-1]

    def implode(self,separator="",*,key=None):
        """Join selected string values without silently coercing nulls or objects."""
        if not isinstance(separator,str):raise TypeError("Expected string separator")
        values=map(_selector(key),self)
        return separator.join(values)

    def sum(self,key=None):return sum(map(_selector(key),self))
    def mode(self,key=None):
        """Return all most frequent hashable values in first-seen order."""
        counts=self.count_by(key)
        if not counts:return Collection()
        highest=max(counts.values())
        return Collection(value for value,count in counts.items() if count==highest)

    def average(self,key=None):return mean(map(_selector(key),self)) if self._items else None
    def min(self,key=None,default=None):return min(map(_selector(key),self),default=default)
    def max(self,key=None,default=None):return max(map(_selector(key),self),default=default)


    def intersperse(self,separator):
        def generate():
            for index,item in enumerate(self):
                if index:yield separator
                yield item
        return Collection(generate())

    def prepend(self,*items):
        return Collection(chain(items,self))

    def append(self,*items):
        return Collection(chain(self,items))

    def take_last(self,n):
        n=_count(n)
        return Collection(self._items[-n:] if n else ())

    def skip_last(self,n):
        n=_count(n)
        return Collection(self._items[:-n] if n else self._items)

    def is_not_empty(self):
        """Return whether the collection contains at least one item."""
        return not self.is_empty()

    def contains_strict(self, value):
        """Check equality without treating booleans and integers as identical."""
        return any(type(item) is type(value) and item == value for item in self)

    def doesnt_contain(self, value):
        return not self.contains(value)

    def where_null(self, key):
        """Select explicitly null fields, excluding missing fields."""
        missing = object()
        return self.filter(lambda item: data_get(item, key, missing) is None)

    def where_not_null(self, key):
        """Select present non-null fields."""
        missing = object()
        def matches(item):
            value = data_get(item, key, missing)
            return value is not missing and value is not None
        return self.filter(matches)

    def where_between(self, key, lower, upper):
        """Select present comparable fields in the inclusive interval."""
        if lower > upper:
            raise ValueError("Invalid interval")
        missing = object()
        def matches(item):
            value = data_get(item, key, missing)
            return value is not missing and value is not None and lower <= value <= upper
        return self.filter(matches)

    def where_not_between(self, key, lower, upper):
        """Select present comparable fields outside the inclusive interval."""
        if lower > upper:
            raise ValueError("Invalid interval")
        missing = object()
        def matches(item):
            value = data_get(item, key, missing)
            return value is not missing and value is not None and (value < lower or value > upper)
        return self.filter(matches)

    def first_where(self, key, value, default=None):
        """Return the first matching field or the supplied default."""
        missing = object()
        return self.first(lambda item: data_get(item, key, missing) == value, default=default)

    def nth(self, step, offset=0):
        """Return every step-th item starting at the nonnegative offset."""
        return Collection(self._items[_count(offset)::_count(step, positive=True)])

    def combine(self, values):
        """Pair unique hashable keys with an equal-length iterable of values."""
        result = {}
        for key, value in zip(self, values, strict=True):
            if key in result:
                raise ValueError("Duplicate collection key")
            result[key] = value
        return result


    def map_indexed(self,fn):
        return Collection(fn(i,v) for i,v in enumerate(self))

    def filter_indexed(self,fn):
        return Collection(v for i,v in enumerate(self) if fn(i,v))

    def scan(self,fn,initial):
        from itertools import accumulate
        return Collection(islice(accumulate(self,fn,initial=initial),1,None))

    def partition_at(self,index):
        index=_count(index)
        return self.take(index),self.skip(index)

    def replace_at(self,index,value):
        index=_count(index)
        if index>=len(self): raise IndexError(index)
        return Collection((*self._items[:index],value,*self._items[index+1:]))

    def insert_at(self,index,value):
        index=_count(index)
        if index>len(self): raise IndexError(index)
        return Collection((*self._items[:index],value,*self._items[index:]))

    def remove_at(self,index):
        index=_count(index)
        if index>=len(self): raise IndexError(index)
        return Collection((*self._items[:index],*self._items[index+1:]))

    def rotate(self,steps=1):
        if type(steps) is not int: raise TypeError('Expected integer')
        if not self: return self
        n=steps%len(self)
        return Collection(self._items[n:]+self._items[:n])

    def pairwise(self):
        from itertools import pairwise
        return Collection(pairwise(self))

    def window_sums(self,size,step=1):
        return Collection(sum(window) for window in self.sliding(size,step))

    def take_until(self, predicate):
        """Return items before the first matching item."""
        from itertools import takewhile
        return Collection(takewhile(lambda value: not predicate(value), self))

    def skip_until(self, predicate):
        """Return items starting with the first matching item."""
        from itertools import dropwhile
        return Collection(dropwhile(lambda value: not predicate(value), self))

    def when(self, condition, callback, otherwise=None):
        """Apply a synchronous collection transformation conditionally."""
        from .orm_tools import sync_call
        if type(condition) is not bool or not callable(callback) or (otherwise is not None and not callable(otherwise)):
            raise TypeError('Invalid conditional transformation')
        action = callback if condition else otherwise
        if action is None:
            return self
        result = sync_call(action, self)
        if not isinstance(result, Collection):
            raise TypeError('Expected Collection')
        return result

    def unless(self, condition, callback, otherwise=None):
        if type(condition) is not bool:
            raise TypeError('Expected bool')
        return self.when(not condition, callback, otherwise)

    def search(self, predicate, default=None):
        """Return the index of the first matching value."""
        return next((index for index, value in enumerate(self) if predicate(value)), default)

    def where_strict(self, key, expected):
        missing = object()
        def matches(item):
            value = data_get(item, key, missing)
            return value is not missing and type(value) is type(expected) and value == expected
        return self.filter(matches)

    def where_missing(self, key):
        missing = object()
        return self.filter(lambda item: data_get(item, key, missing) is missing)

    def where_present(self, key):
        missing = object()
        return self.filter(lambda item: data_get(item, key, missing) is not missing)

    def lazy(self):
        """Create a fresh single-pass lazy view of this immutable snapshot."""
        return LazyCollection(self)

    def zip_longest(self, *sources, fillvalue=None):
        """Align finite sequences without discarding unmatched tails."""
        from itertools import zip_longest
        return Collection(zip_longest(self, *sources, fillvalue=fillvalue))


    def map_into(self, constructor):
        """Construct an object for each item using a synchronous callable."""
        from .orm_tools import sync_call
        if not callable(constructor):
            raise TypeError("Expected constructor")
        return Collection(sync_call(constructor, value) for value in self)

    def collapse(self):
        """Collapse one level of lists, tuples and collections, retaining scalars."""
        return self.flatten(1)

    def flatten(self, depth=None):
        """Flatten nested sequence containers without expanding strings or mappings."""
        if depth is not None:
            _count(depth)
        def walk():
            stack = [(iter(self), depth, None)]
            active = set()
            while stack:
                iterator, remaining, identity = stack[-1]
                try:
                    item = next(iterator)
                except StopIteration:
                    stack.pop()
                    if identity is not None:
                        active.remove(identity)
                    continue
                if isinstance(item, (list, tuple, Collection)) and remaining != 0:
                    if id(item) in active:
                        raise ValueError("Cyclic collection")
                    active.add(id(item))
                    stack.append((iter(item), None if remaining is None else remaining - 1, id(item)))
                else:
                    yield item
        return Collection(walk())

    def ensure(self, *types):
        """Assert that all items are instances of one of the specified types."""
        if not types or any(not isinstance(t, type) for t in types):
            raise TypeError("Expected types")
        for index, item in enumerate(self):
            if not isinstance(item, types):
                raise TypeError(f"Unexpected item type at index {index}")
        return self

    def count_where(self, predicate):
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected predicate")
        return sum(bool(sync_call(predicate, value)) for value in self)

    def percentage(self, predicate):
        """Percentage of items matching the predicate, or None when empty."""
        count = self.count_where(predicate)
        return 100 * count / len(self) if self else None

    def random_sample(self, count=1, *, rng=None):
        """Sample without replacement; inject a seeded Random for tests."""
        from random import Random, SystemRandom
        count = _count(count)
        if count > len(self):
            raise ValueError("Sample exceeds collection size")
        if rng is not None and not isinstance(rng, Random):
            raise TypeError("Expected Random instance")
        return Collection((rng if rng is not None else SystemRandom()).sample(self._items, count))

    def shuffled(self, *, rng=None):
        """Return a shuffled copy without mutating the original."""
        return self.random_sample(len(self), rng=rng)

    def sort_by_many(self, *orders):
        """Stable lexicographic ordering by (selector, descending) pairs."""
        if not orders:
            return self
        selectors = []
        for key, descending in orders:
            if type(descending) is not bool:
                raise TypeError("Expected boolean sort direction")
            selectors.append((_selector(key), descending))
        result = self.all()
        for select, descending in reversed(selectors):
            result.sort(key=select, reverse=descending)
        return Collection(result)

    def last_index_where(self, predicate, default=None):
        """Find the last matching index, stopping at the first match in reverse."""
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected predicate")
        for index in range(len(self) - 1, -1, -1):
            if sync_call(predicate, self[index]):
                return index
        return default



    def top_k(self, count, *, key=None, max_items=1000000):
        """Return the largest items in stable best-first order."""
        from .collection_bounded_selection import ranked_items
        return Collection(ranked_items(self, count, key=key, max_items=max_items))

    def bottom_k(self, count, *, key=None, max_items=1000000):
        """Return the smallest items in stable best-first order."""
        from .collection_bounded_selection import ranked_items
        return Collection(ranked_items(self, count, key=key, largest=False, max_items=max_items))

    def reservoir_sample(self, count, *, rng=None, max_items=1000000):
        """Return a bounded uniform sample without replacement in source order."""
        from .collection_bounded_selection import reservoir_items
        return Collection(reservoir_items(self, count, rng=rng, max_items=max_items))


    def relational_join(self,right,*,left_keys,right_keys=None,how="inner",nulls_match=False,
                        cardinality="many_to_many",max_inputs=10000,max_output=100000):
        """Join mapping rows with bounded output; retain original row identity."""
        from .collection_relational_join import relational_join
        return Collection(relational_join(self,right,left_keys=left_keys,right_keys=right_keys,
            how=how,nulls_match=nulls_match,cardinality=cardinality,max_inputs=max_inputs,max_output=max_output))

    def inner_join(self,right,**options):
        return self.relational_join(right,how="inner",**options)

    def left_join(self,right,**options):
        return self.relational_join(right,how="left",**options)

    def right_join(self,right,**options):
        return self.relational_join(right,how="right",**options)

    def full_join(self,right,**options):
        return self.relational_join(right,how="full",**options)

    def semi_join(self,right,**options):
        return self.relational_join(right,how="semi",**options)

    def anti_join(self,right,**options):
        return self.relational_join(right,how="anti",**options)

    def require_join_match(self,right,**options):
        """Reject any unmatched left row rather than silently dropping it."""
        result=self.left_join(right,**options)
        if any(match is None for _,match in result):
            raise ValueError("Unmatched join key")
        return result

    def project_join(self,left_fields,right_fields):
        """Project join pairs into a new collection with disjoint field names."""
        from .collection_relational_join import join_project
        for fields in (left_fields,right_fields):
            if (not isinstance(fields,(list,tuple)) or len(fields)>100
                    or any(not isinstance(k,str) or not k for k in fields)
                    or len(set(fields))!=len(fields)):
                raise ValueError("Invalid join projection")
        return Collection(join_project(self,left_fields,right_fields))


    def bag_counts(self,*,maximum=100000):
        from .collection_multiset_operations import bounded_bag_counts
        return dict(bounded_bag_counts(self,maximum=maximum))

    def bag_intersection(self,other,*,maximum=100000):
        from .collection_multiset_operations import bounded_bag_pair
        a,b=bounded_bag_pair(self,other,maximum=maximum)
        return Collection((a&b).elements())

    def bag_union(self,other,*,maximum=100000):
        from .collection_multiset_operations import bounded_bag_pair
        a,b=bounded_bag_pair(self,other,maximum=maximum)
        return Collection((a|b).elements())

    def bag_difference(self,other,*,maximum=100000):
        from .collection_multiset_operations import bounded_bag_pair
        a,b=bounded_bag_pair(self,other,maximum=maximum)
        return Collection((a-b).elements())

    def bag_sum(self,other,*,maximum=100000):
        from .collection_multiset_operations import bounded_bag_pair
        a,b=bounded_bag_pair(self,other,maximum=maximum)
        return Collection((a+b).elements())

    def bag_symmetric_difference(self,other,*,maximum=100000):
        from .collection_multiset_operations import bounded_bag_pair
        a,b=bounded_bag_pair(self,other,maximum=maximum)
        return Collection(chain((a-b).elements(),(b-a).elements()))

    def bag_equal(self,other,*,maximum=100000):
        from .collection_multiset_operations import bounded_bag_pair
        a,b=bounded_bag_pair(self,other,maximum=maximum)
        return a==b

    def bag_contains(self,other,*,maximum=100000):
        from .collection_multiset_operations import bounded_bag_pair
        a,b=bounded_bag_pair(self,other,maximum=maximum)
        return not (b-a)

    def bag_disjoint(self,other,*,maximum=100000):
        from .collection_multiset_operations import bounded_bag_pair
        a,b=bounded_bag_pair(self,other,maximum=maximum)
        return not (a&b)

    def bag_reconcile(self,expected,*,maximum=100000):
        from .collection_multiset_operations import bounded_bag_pair
        a,b=bounded_bag_pair(self,expected,maximum=maximum)
        return {"shortages":dict(b-a),"surpluses":dict(a-b),"matched":dict(a&b)}



    def when_empty(self, callback, otherwise=None):
        return self.when(self.is_empty(), callback, otherwise)

    def when_not_empty(self, callback, otherwise=None):
        return self.when(self.is_not_empty(), callback, otherwise)

    def unless_empty(self, callback, otherwise=None):
        return self.when_not_empty(callback, otherwise)

    def unless_not_empty(self, callback, otherwise=None):
        return self.when_empty(callback, otherwise)

    def pipe_through(self, callbacks):
        """Pass the collection through an ordered chain of synchronous callbacks."""
        from .orm_tools import sync_call
        stages = tuple(islice(callbacks, 101))
        if len(stages) > 100 or any(not callable(stage) for stage in stages):
            raise ValueError("Invalid pipeline")
        value = self
        for stage in stages:
            value = sync_call(stage, value)
        return value



    def group_reduce(self, key, reducer, initial_factory, *, max_groups=10000):
        """Aggregate each group independently without materializing grouped lists."""
        from .orm_tools import sync_call
        if not callable(reducer) or not callable(initial_factory):
            raise TypeError("Expected reducer and initial factory")
        if type(max_groups) is not int or not 1 <= max_groups <= 100000:
            raise ValueError("Invalid group budget")
        select = _selector(key)
        groups = {}
        for item in self:
            group = sync_call(select, item)
            if group not in groups:
                if len(groups) >= max_groups:
                    raise ValueError("Group budget exceeded")
                groups[group] = sync_call(initial_factory)
            groups[group] = sync_call(reducer, groups[group], item)
        return groups


def collect(items=()):return Collection(items)


from .stream_controls import StreamControls


class LazyCollection(StreamControls):
    """Single-pass, lazy stream; each source is consumed only once."""
    def __init__(self,items):self._iterator=iter(items)
    def __iter__(self):return self._iterator
    def enumerate(self,start=0):
        """Pair each streamed value with its index."""
        if type(start) is not int:raise ValueError("Invalid starting index")
        return LazyCollection(enumerate(self,start))

    def zip(self,*sources,strict=False):
        """Pair source items lazily, stopping at the shortest unless strict."""
        if type(strict) is not bool:raise ValueError("Invalid strict zip policy")
        return LazyCollection(zip(self,*sources,strict=strict))

    def unique(self,key=None):
        """Yield the first item for each hashable selected value."""
        select=_selector(key)
        def generate():
            seen=set()
            for item in self:
                marker=select(item)
                if marker not in seen:
                    seen.add(marker)
                    yield item
        return LazyCollection(generate())

    def tap_each(self,callback):
        """Observe items as downstream consumers request them."""
        def observe():
            for item in self:
                callback(item)
                yield item
        return LazyCollection(observe())

    def map(self,callback):return LazyCollection(map(callback,self))
    def filter(self,callback=bool):return LazyCollection(filter(callback,self))
    def reject(self,callback):return self.filter(lambda value:not callback(value))
    def flat_map(self,callback):
        return LazyCollection(chain.from_iterable(map(callback,self)))
    def pluck(self,key):
        return self.map(_selector(key))
    def take(self,n):return LazyCollection(islice(self,_count(n)))
    def skip(self,n):return LazyCollection(islice(self,_count(n),None))
    def take_while(self,callback):
        from itertools import takewhile
        return LazyCollection(takewhile(callback,self))
    def skip_while(self,callback):
        from itertools import dropwhile
        return LazyCollection(dropwhile(callback,self))
    def chunk(self,size):
        size=_count(size,positive=True)
        def batches():
            while True:
                batch=list(islice(self,size))
                if not batch:return
                yield Collection(batch)
        return LazyCollection(batches())
    def first(self,callback=None,default=None):
        """Consume only until the first matching item."""
        if callback is not None and not callable(callback):raise TypeError("Expected predicate")
        for item in self:
            if callback is None or callback(item):return item
        return default

    def first_or_fail(self, callback=None):
        for item in self:
            if callback is None or callback(item):
                return item
        raise LookupError('No matching collection item')

    def sole(self, callback=None):
        matches = (item for item in self if callback is None or callback(item))
        missing = object()
        first = next(matches, missing)
        if first is missing:
            raise LookupError('No matching collection item')
        if next(matches, missing) is not missing:
            raise ValueError('Multiple matching collection items')
        return first

    def contains(self,value):
        """Consume through the first matching item using Python equality."""
        return any(item==value for item in self)

    def chunk_while(self,callback,*,max_size=10000):
        """Group adjacent items while a predicate accepts the next item."""
        if not callable(callback):raise TypeError("Expected chunk predicate")
        if type(max_size) is not int or not 1<=max_size<=100000:
            raise ValueError("Invalid maximum chunk size")
        def generate():
            group=[]
            for item in self:
                if group and (len(group)>=max_size or not callback(item,group[-1])):
                    yield Collection(group)
                    group=[]
                group.append(item)
            if group:yield Collection(group)
        return LazyCollection(generate())

    def reduce(self,callback,initial):
        """Fold remaining items without creating an intermediate collection."""
        if not callable(callback):raise TypeError("Expected reduction callback")
        return reduce(callback,self,initial)

    def sliding(self,size,step=1):
        """Yield complete windows from a single-pass iterator."""
        from collections import deque
        if type(size) is not int or not 1<=size<=100000 or type(step) is not int or not 1<=step<=100000:
            raise ValueError("Invalid sliding window")
        def generate():
            window=deque(maxlen=size)
            for index,item in enumerate(self):
                window.append(item)
                if len(window)==size and (index-size+1)%step==0:
                    yield Collection(window)
        return LazyCollection(generate())

    def every(self,callback):
        """Test all remaining items, stopping at the first failure."""
        if not callable(callback):raise TypeError("Expected predicate")
        return all(callback(item) for item in self)

    def some(self,callback):
        """Test whether any remaining item satisfies a predicate."""
        if not callable(callback):raise TypeError("Expected predicate")
        return any(callback(item) for item in self)

    def count(self):
        """Count remaining elements without materializing them."""
        return sum(1 for _ in self)

    def concat(self,items):
        """Append another iterable without eagerly consuming either source."""
        return LazyCollection(chain(self,items))

    def sum(self,key=None):
        """Sum remaining selected values without creating an eager collection."""
        return sum(map(_selector(key),self))

    def average(self,key=None):
        """Return the arithmetic mean of a finite stream, or None if empty."""
        from statistics import StatisticsError,mean
        try:return mean(map(_selector(key),self))
        except StatisticsError:return None

    def min(self,key=None,default=None):
        return min(map(_selector(key),self),default=default)

    def max(self,key=None,default=None):
        return max(map(_selector(key),self),default=default)

    def last(self,callback=None,default=None):
        if callback is not None and not callable(callback):raise TypeError("Expected predicate")
        result=default
        for item in self:
            if callback is None or callback(item):result=item
        return result

    def map_spread(self,callback):
        if not callable(callback):raise TypeError("Expected callback")
        return LazyCollection(callback(*item) for item in self)

    def intersperse(self,separator):
        def generate():
            first=True
            for item in self:
                if not first:yield separator
                first=False
                yield item
        return LazyCollection(generate())

    def where(self,key,value):
        select=_selector(key)
        return self.filter(lambda item:select(item)==value)

    def where_in(self,key,values):
        select=_selector(key)
        choices=tuple(values)
        return self.filter(lambda item:select(item) in choices)

    def where_not_in(self,key,values):
        select=_selector(key)
        choices=tuple(values)
        return self.filter(lambda item:select(item) not in choices)

    def prepend(self,*items):
        return LazyCollection(chain(items,self))

    def append(self,*items):
        return LazyCollection(chain(self,items))

    def scan(self,callback,initial):
        """Yield each intermediate accumulator without materializing the source."""
        if not callable(callback):raise TypeError("Expected reduction callback")
        def generate():
            state=initial
            for item in self:
                state=callback(state,item)
                yield state
        return LazyCollection(generate())

    def collect(self):return Collection(self)
    def all(self):return list(self)

    def map_indexed(self,callback):
        return LazyCollection(callback(i,v) for i,v in enumerate(self))

    def filter_indexed(self,callback):
        return LazyCollection(v for i,v in enumerate(self) if callback(i,v))

    def nth(self,step,offset=0):
        return LazyCollection(islice(self,_count(offset),None,_count(step,positive=True)))

    def pairwise(self):
        from itertools import pairwise
        return LazyCollection(pairwise(self))

    def take_until(self,predicate):
        from itertools import takewhile
        return LazyCollection(takewhile(lambda v:not predicate(v),self))

    def skip_until(self,predicate):
        from itertools import dropwhile
        return LazyCollection(dropwhile(lambda v:not predicate(v),self))

    def window_sums(self,size,step=1):
        return self.sliding(size,step).map(sum)

    def where_null(self,key):
        return self.filter(lambda v:data_get(v,key) is None)

    def where_not_null(self,key):
        return self.filter(lambda v:data_get(v,key) is not None)

    def bounded(self,maximum):
        maximum=_count(maximum)
        def items():
            for i,value in enumerate(self):
                if i>=maximum: raise ValueError('Collection exceeds budget')
                yield value
        return LazyCollection(items())

    def where_strict(self, key, expected):
        missing = object()
        return self.filter(lambda row: (value := data_get(row, key, missing)) is not missing and type(value) is type(expected) and value == expected)

    def where_present(self, key):
        missing = object()
        return self.filter(lambda row: data_get(row, key, missing) is not missing)

    def where_missing(self, key):
        missing = object()
        return self.filter(lambda row: data_get(row, key, missing) is missing)

    def zip_longest(self, *sources, fillvalue=None):
        from itertools import zip_longest
        return LazyCollection(zip_longest(self, *sources, fillvalue=fillvalue))

    def search(self, predicate, default=None):
        return next((i for i, value in enumerate(self) if predicate(value)), default)

    def first_where(self, key, expected, default=None):
        missing = object()
        return self.first(lambda row: (value := data_get(row,key,missing)) is not missing and value == expected, default=default)

    def count_where(self, predicate):
        return sum(1 for value in self if predicate(value))

    def contains_strict(self, expected):
        return any(type(value) is type(expected) and value == expected for value in self)

    def chain_map(self, *callbacks):
        if any(not callable(callback) for callback in callbacks):
            raise TypeError('Expected callable transformations')
        result = self
        for callback in callbacks:
            result = result.map(callback)
        return result

    def reduce_while(self, callback, predicate, initial):
        from .orm_tools import sync_call
        result = initial
        for item in self:
            if not sync_call(predicate, result, item):
                break
            result = sync_call(callback, result, item)
        return result

    def drop_last(self, count=1):
        """Stream all but the final count items using bounded lookahead."""
        from collections import deque
        count = _count(count)
        def generate():
            buffer = deque()
            for item in self:
                buffer.append(item)
                if len(buffer) > count:
                    yield buffer.popleft()
        return LazyCollection(generate())

    def take_last(self, count):
        """Keep only the final count items of a finite stream."""
        from collections import deque
        count = _count(count)
        def generate():
            if count:
                yield from deque(self, maxlen=count)
        return LazyCollection(generate())

    def distinct_consecutive(self, key=None):
        """Collapse adjacent equal keys without retaining all previously seen keys."""
        select = _selector(key)
        def generate():
            first = True
            previous = None
            for item in self:
                marker = select(item)
                if first or marker != previous:
                    yield item
                first, previous = False, marker
        return LazyCollection(generate())

    def interleave(self, *sources):
        """Round-robin across sources, removing exhausted iterators."""
        from collections import deque
        def generate():
            active = deque(iter(s) for s in (self, *sources))
            while active:
                source = active.popleft()
                try:
                    item = next(source)
                except StopIteration:
                    continue
                yield item
                active.append(source)
        return LazyCollection(generate())

    def merge_sorted(self, *sources, key=None, descending=False):
        """Merge already sorted streams with one item of lookahead per input."""
        from heapq import merge
        if type(descending) is not bool:
            raise TypeError("Expected boolean direction")
        return LazyCollection(merge(self, *sources, key=_selector(key), reverse=descending))

    def repeat_each(self, count):
        """Repeat each streamed item count times before advancing the source."""
        from itertools import repeat
        count = _count(count)
        return LazyCollection(chain.from_iterable(repeat(item, count) for item in self) if count else ())

    def step_between(self, callback):
        """Insert a computed value between each adjacent pair of source items."""
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected callback")
        def generate():
            iterator = iter(self)
            try:
                previous = next(iterator)
            except StopIteration:
                return
            yield previous
            for item in iterator:
                yield sync_call(callback, previous, item)
                yield item
                previous = item
        return LazyCollection(generate())

    def batch_exact(self, size):
        """Yield fixed-size batches; reject a partial trailing batch."""
        size = _count(size, positive=True)
        def generate():
            for batch in self.chunk(size):
                if len(batch) != size:
                    raise ValueError("Incomplete final batch")
                yield batch
        return LazyCollection(generate())

    def running_extrema(self, key=None):
        """Yield the lowest and highest original items observed so far."""
        select = _selector(key)
        def generate():
            first = True
            for item in self:
                marker = select(item)
                if first:
                    low = high = item
                    lo = hi = marker
                    first = False
                else:
                    if marker < lo:
                        low, lo = item, marker
                    if marker > hi:
                        high, hi = item, marker
                yield low, high
        return LazyCollection(generate())

    def consume(self, count=None):
        """Discard up to count items (or exhaust a finite source) and return consumed count."""
        if count is not None:
            count = _count(count)
        source = self if count is None else islice(self, count)
        return sum(1 for _ in source)

    def top_k(self, count, *, key=None, max_items=1000000):
        """Return the largest items in stable best-first order."""
        from .collection_bounded_selection import ranked_items
        return Collection(ranked_items(self, count, key=key, max_items=max_items))

    def bottom_k(self, count, *, key=None, max_items=1000000):
        """Return the smallest items in stable best-first order."""
        from .collection_bounded_selection import ranked_items
        return Collection(ranked_items(self, count, key=key, largest=False, max_items=max_items))

    def reservoir_sample(self, count, *, rng=None, max_items=1000000):
        """Return a bounded uniform sample without replacement in source order."""
        from .collection_bounded_selection import reservoir_items
        return Collection(reservoir_items(self, count, rng=rng, max_items=max_items))

    def external_sort(self, **options):
        """Return a context manager yielding a disk-backed sorted iterator."""
        from .collection_external_sort import external_sort
        return external_sort(self, **options)


    def where_between(self,key,lower,upper):
        """Stream present fields in the inclusive range."""
        if lower>upper:raise ValueError("Invalid interval")
        missing=object()
        return self.filter(lambda row:(v:=data_get(row,key,missing)) is not missing
                           and v is not None and lower<=v<=upper)

    def where_not_between(self,key,lower,upper):
        if lower>upper:raise ValueError("Invalid interval")
        missing=object()
        return self.filter(lambda row:(v:=data_get(row,key,missing)) is not missing
                           and v is not None and (v<lower or v>upper))

    def map_into(self,constructor):
        from .orm_tools import sync_call
        if not callable(constructor):raise TypeError("Expected constructor")
        return LazyCollection(sync_call(constructor,v) for v in self)

    def collapse(self):
        def generate():
            for value in self:
                if isinstance(value,(list,tuple,Collection)):
                    yield from value
                else:yield value
        return LazyCollection(generate())

    def ensure(self,*types):
        if not types or any(not isinstance(t,type) for t in types):
            raise TypeError("Expected types")
        def generate():
            for index,item in enumerate(self):
                if not isinstance(item,types):raise TypeError(f"Unexpected item type at index {index}")
                yield item
        return LazyCollection(generate())

    def percentage(self,predicate,*,max_items=1000000):
        from .orm_tools import sync_call
        if not callable(predicate):raise TypeError("Expected predicate")
        if type(max_items) is not int or not 1<=max_items<=1000000:raise ValueError("Invalid item budget")
        matched=total=0
        for value in self.bounded(max_items):
            total+=1
            matched+=int(bool(sync_call(predicate,value)))
        return 100*matched/total if total else None

    def pad(self,size,value=None):
        """Right-pad a stream without truncation or eager collection."""
        if type(size) is not int or not 0<=size<=1000000:raise ValueError("Invalid right-pad size")
        def generate():
            count=0
            for item in self:
                count+=1
                yield item
            for _ in range(max(0,size-count)):yield value
        return LazyCollection(generate())

    def sole_value(self,key,callback=None):
        from .orm_tools import sync_call
        if callback is not None and not callable(callback):raise TypeError("Expected predicate")
        return _selector(key)(self.sole(None if callback is None else lambda row:sync_call(callback,row)))

    def batch_padded(self,size,*,fill=None):
        if type(size) is not int or not 1<=size<=100000:raise ValueError("Invalid batch size")
        return self.chunk(size).map(lambda batch:Collection(batch).pad(size,fill))

    def join(self,separator="",final_separator=None,*,key=None,max_chars=1048576,max_items=1000000):
        """Join a finite stream with bounded output and one item of lookahead."""
        from io import StringIO
        from .orm_tools import sync_call
        if not isinstance(separator,str) or (final_separator is not None and not isinstance(final_separator,str)):
            raise TypeError("Expected string separators")
        if type(max_chars) is not int or not 0<=max_chars<=16777216 or type(max_items) is not int or not 1<=max_items<=1000000:
            raise ValueError("Invalid join budget")
        output=StringIO()
        select=_selector(key)
        used=0
        def write(text):
            nonlocal used
            used+=len(text)
            if used>max_chars:raise ValueError("Join output exceeds budget")
            output.write(text)
        source=iter(self.bounded(max_items))
        missing=object()
        def selected(item):
            value=sync_call(select,item)
            if not isinstance(value,str):raise TypeError("Expected string values")
            return value
        first=next(source,missing)
        if first is missing:return ""
        write(selected(first))
        previous=next(source,missing)
        if previous is missing:return output.getvalue()
        previous=selected(previous)
        for item in source:
            write(separator);write(previous)
            previous=selected(item)
        write(separator if final_separator is None else final_separator);write(previous)
        return output.getvalue()


    def _bounded_eager(self, max_items):
        """Materialize a finite stream with an explicit memory budget."""
        if type(max_items) is not int or not 1 <= max_items <= 1000000:
            raise ValueError("Invalid collection budget")
        return Collection(self.bounded(max_items))

    def count_by(self, key=None, *, max_items=100000):
        """Count selected values in first-seen order in one pass."""
        from .orm_tools import sync_call
        select = _selector(key)
        if type(max_items) is not int or not 1 <= max_items <= 1000000:
            raise ValueError("Invalid collection budget")
        counts = {}
        for item in self.bounded(max_items):
            marker = sync_call(select, item)
            counts[marker] = counts.get(marker, 0) + 1
        return counts

    def group_by(self, key, *, max_items=100000):
        from .orm_tools import sync_call
        select = _selector(key)
        return self._bounded_eager(max_items).group_by(lambda item: sync_call(select, item))

    def key_by(self, key, *, max_items=100000):
        """Index records by key; the last matching record wins."""
        from .orm_tools import sync_call
        select = _selector(key)
        if type(max_items) is not int or not 1 <= max_items <= 1000000:
            raise ValueError("Invalid collection budget")
        return {sync_call(select, item): item for item in self.bounded(max_items)}

    def map_to_groups(self, callback, *, max_items=100000, max_pairs=100000):
        """Group mapping results while bounding both inputs and emitted pairs."""
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected grouping callback")
        if any(type(n) is not int or not 1 <= n <= 1000000 for n in (max_items, max_pairs)):
            raise ValueError("Invalid grouping budget")
        groups = {}
        count = 0
        for item in self.bounded(max_items):
            values = sync_call(callback, item)
            if not isinstance(values, Mapping):
                raise TypeError("Expected mapping result")
            for key, value in values.items():
                count += 1
                if count > max_pairs:
                    raise ValueError("Grouping output exceeds budget")
                groups.setdefault(key, []).append(value)
        return {key: Collection(values) for key, values in groups.items()}

    def partition(self, callback, *, max_items=100000):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected partition callback")
        if type(max_items) is not int or not 1 <= max_items <= 1000000:
            raise ValueError("Invalid collection budget")
        yes, no = [], []
        for item in self.bounded(max_items):
            (yes if sync_call(callback, item) else no).append(item)
        return Collection(yes), Collection(no)

    def duplicates(self, key=None, *, max_items=100000):
        """Yield repeated records lazily, preserving source order."""
        from .orm_tools import sync_call
        select = _selector(key)
        if type(max_items) is not int or not 1 <= max_items <= 1000000:
            raise ValueError("Invalid collection budget")
        def generate():
            seen = set()
            for item in self.bounded(max_items):
                marker = sync_call(select, item)
                if marker in seen:
                    yield item
                else:
                    seen.add(marker)
        return LazyCollection(generate())

    def median(self, key=None, *, max_items=100000):
        from .orm_tools import sync_call
        select = _selector(key)
        return self._bounded_eager(max_items).median(lambda item: sync_call(select, item))

    def mode(self, key=None, *, max_items=100000):
        counts = self.count_by(key, max_items=max_items)
        if not counts:
            return Collection()
        highest = max(counts.values())
        return Collection(value for value, count in counts.items() if count == highest)

    def sort_by(self, key=None, *, descending=False, max_items=100000):
        """Defer a stable, bounded sort until iteration begins."""
        from .orm_tools import sync_call
        select = _selector(key)
        if type(descending) is not bool:
            raise ValueError("Invalid sort direction")
        if type(max_items) is not int or not 1 <= max_items <= 1000000:
            raise ValueError("Invalid collection budget")
        def generate():
            yield from self._bounded_eager(max_items).sort_by(
                lambda item: sync_call(select, item), descending=descending)
        return LazyCollection(generate())

    def reverse(self, *, max_items=100000):
        """Defer bounded reversal until iteration begins."""
        if type(max_items) is not int or not 1 <= max_items <= 1000000:
            raise ValueError("Invalid collection budget")
        def generate():
            yield from self._bounded_eager(max_items).reverse()
        return LazyCollection(generate())

    def group_reduce(self, key, reducer, initial_factory, *, max_groups=10000, max_items=1000000):
        """Reduce streaming groups with independent group and input budgets."""
        from .orm_tools import sync_call
        if not callable(reducer) or not callable(initial_factory):
            raise TypeError("Expected reducer and initial factory")
        if type(max_groups) is not int or not 1<=max_groups<=100000 or type(max_items) is not int or not 1<=max_items<=1000000:
            raise ValueError("Invalid aggregation budget")
        select=_selector(key)
        result={}
        for index,item in enumerate(self):
            if index>=max_items:
                raise ValueError("Item budget exceeded")
            group=sync_call(select,item)
            if group not in result:
                if len(result)>=max_groups:
                    raise ValueError("Group budget exceeded")
                result[group]=sync_call(initial_factory)
            result[group]=sync_call(reducer,result[group],item)
        return result
