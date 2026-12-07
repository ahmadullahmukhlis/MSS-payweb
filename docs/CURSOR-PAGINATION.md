# Cursor pagination

CursorPaginator provides signed keyset pagination over a single integer primary key. It fetches at most per_page+1 matching rows, never uses OFFSET or a total count, applies default soft-delete filtering, and supports forward traversal in ascending or descending order.

    pager = CursorPaginator(signing_key)
    result = pager.page(Product, session, Product.owner_id == user['id'],
        scope=f"products:owner:{user['id']}", per_page=20, cursor=cursor)
    return {**result, 'data': [ProductResource.item(row) for row in result['data']]}

Use a dedicated randomly generated signing key. The scope is required and must be derived on the server from the authenticated principal and ALL active filter values, including any search term or visibility mode. The framework signs the scope, model identity, page size, order direction, last key and expiration. It does not derive or verify the scope against SQL predicates; apply the same complete authorization filters on every page, and return HTTP 400 for an invalid cursor. Never serialize arbitrary model data without a public schema.

Cursors are signed but not encrypted or single-use. They are valid until expiry and do not grant access. Pagination is not a transactional snapshot: inserts, updates and deletions between pages affect results. Deleted boundary rows do not prevent continuation. This version supports single signed 64-bit integer primary keys, one ordering column, and next-page traversal; composite keys, multi-column order and previous-page links remain future work. No total-count queries are issued.

Reference: https://laravel.com/docs/pagination#cursor-pagination
