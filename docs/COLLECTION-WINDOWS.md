# collection-windows

Opt-in APIs in `pyweb.collection_windows`.

Iterators may be single-use; operations that materialize inputs require finite trusted collections. Combinatorial results may be large.

- `batched`: `list(batched([1,2,3],2))==[(1,2),(3,)]`
- `take`: `take(range(10),2)==[0,1]`
- `drop`: `list(drop([1,2,3],2))==[3]`
- `interleave`: `list(interleave([1,2],[3]))==[1,3,2]`
- `flatten_once`: `list(flatten_once([[1],[2]]))==[1,2]`
- `scan`: `list(scan([1,2],lambda a,b:a+b,0))==[0,1,3]`
- `tail`: `tail(range(5),2)==[3,4]`
- `consecutive_groups`: `consecutive_groups('aab',str)==[('a',['a','a']),('b',['b'])]`
- `insert_between`: `list(insert_between([1,2],0))==[1,0,2]`
- `combinations_of`: `list(combinations_of([1,2,3],2))==[(1,2),(1,3),(2,3)]`
- `cartesian_rows`: `list(cartesian_rows([1,2],['a']))==[(1,'a'),(2,'a')]`
- `enumerate_from`: `list(enumerate_from(['a']))==[(1,'a')]`

Run `python -m pytest -q tests/test_collection_windows.py`.
