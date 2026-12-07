# pagination-links

Opt-in helpers in `pyweb.pagination_links`.

- `page_url`: `page_url('/x?a=1&page=2',3)=='/x?a=1&page=3'`
- `page_count`: `page_count(21,10)==3`
- `page_offset`: `page_offset(3,10)==20`
- `item_bounds`: `item_bounds(21,3,10)==(21,21)`
- `previous_page`: `previous_page(1) is None`
- `next_page`: `next_page(2,21,10)==3`
- `page_window`: `page_window(5,10,1)==[4,5,6]`
- `numbered_links`: `numbered_links('/x',2,3)[1]['active']`
- `pagination_meta`: `pagination_meta(0,1,10)['from'] is None`
- `navigation_links`: `navigation_links('/x',1,20,10)['next']=='/x?page=2'`
- `link_header`: `link_header({'next':'/x?page=2'})=='</x?page=2>; rel="next"'`
- `paginated_resource`: `paginated_resource([2],1,1,10,'/x',str)['data']==['2']`

Run `python -m pytest -q tests/test_pagination_links.py`. Tests not yet executed.
