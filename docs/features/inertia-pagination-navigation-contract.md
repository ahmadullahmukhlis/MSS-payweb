# Add inertia pagination navigation contract

API module: `pyweb.inertia_pagination_prop_contract`.

- `complete_page(payload)`: `complete_page(page_payload([1],page=1,per_page=1,total=2))`.
- `page_from_sequence(items,*,page=1,per_page=15,maximum=10000)`: `page_from_sequence([1,2,3],page=2,per_page=2)['data']==[3]`.
- `page_url(url,page,*,parameter='page')`: `page_url('/items?sort=name&page=1',2)=='/items?sort=name&page=2'`.
- `page_links(payload,url,*,parameter='page',radius=2)`: `page_links(page_from_sequence([1,2],per_page=1),'/items')[1]['url']=='/items?page=2'`.
- `page_with_links(payload,url,*,parameter='page')`: `page_with_links(page_from_sequence([1,2],per_page=1),'/items')['prev_page_url'] is None`.
- `page_identity(payload,key)`: `page_identity(page_from_sequence([{'id':1}]),'id')==(1,)`.
- `page_slice_fields(payload,fields)`: `page_slice_fields(page_from_sequence([{'id':1,'secret':2}]),['id'])['data']==[{'id':1}]`.
- `page_summary(payload)`: `page_summary(page_from_sequence([1,2],per_page=1))['has_more']`.
- `page_merge_adjacent(previous,current,*,key=None)`: `page_merge_adjacent(page_from_sequence([1,2],per_page=1),page_from_sequence([1,2],per_page=1,page=2))==[1,2]`.
- `page_json(payload,*,max_bytes=65536)`: `'"total":1' in page_json(page_from_sequence([1]))`.

CI execution required before release.
