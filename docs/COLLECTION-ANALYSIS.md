# collection-analysis

Explicit opt-in helpers in `pyweb.collection_analysis`.

- `frequencies`: `frequencies('aba')=={'a':2,'b':1}`
- `duplicates`: `duplicates([1,1,2])==[1]`
- `unique_by`: `unique_by(['A','a','B'],str.lower)==['A','B']`
- `group_by`: `group_by([1,2,3],lambda x:x%2)=={1:[1,3],0:[2]}`
- `index_by`: `index_by(['a','bb'],len)=={1:'a',2:'bb'}`
- `partition`: `partition([1,2,3],lambda x:x>1)==([2,3],[1])`
- `sliding`: `sliding([1,2,3],2)==[[1,2],[2,3]]`
- `running_total`: `list(running_total([1,2,3]))==[1,3,6]`
- `pairwise_difference`: `list(pairwise_difference([1,4,2]))==[3,-2]`
- `zip_strict`: `zip_strict([1],[2])==[(1,2)]`
- `take_until`: `list(take_until([1,2,3],lambda x:x==2))==[1]`
- `mode_all`: `mode_all([1,2,1,2,3])==[1,2]`

Run `python -m pytest -q tests/test_collection_analysis.py`. Tests not executed. Network classification is not an SSRF defense or authorization policy; CSV escaping is not a universal spreadsheet security guarantee.
