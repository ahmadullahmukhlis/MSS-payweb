# Add http pagination link contract

API: `pyweb.http_link_pagination`.

- `page_url(url,page,*,parameter='page')`
- `page_relations(page,last_page)`
- `page_link_map(url,page,last_page,*,parameter='page')`
- `page_link_header(url,page,last_page,*,parameter='page')`
- `page_metadata(total,per_page,page=1)`
- `paginated_headers(url,total,per_page,page=1,*,parameter='page')`
- `apply_pagination_headers(response,url,total,per_page,page=1,*,parameter='page')`
- `page_window(page,last_page,*,radius=2)`
- `page_navigation(url,page,last_page,*,radius=2,parameter='page')`
- `page_slice(items,page,per_page)`

Usage examples in regression tests. CI not verified.
