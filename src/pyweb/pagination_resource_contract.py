"""Validate page data before assembling a public pagination envelope."""
from itertools import islice
from .pagination_links import page_count, item_bounds, paginated_resource


def checked_resource(items, *, total, page, size, url, serialize, maximum_size=100):
    """Build a resource only when the supplied rows match the declared page."""
    if type(maximum_size) is not int or not 1 <= maximum_size <= 10000:
        raise ValueError("Invalid maximum page size")
    last = page_count(total, size)
    if type(page) is not int or not 1 <= page <= last:
        raise ValueError("Page outside inventory")
    if size > maximum_size:
        raise ValueError("Page size exceeds policy")
    if not callable(serialize):
        raise TypeError("Expected serializer")
    first, end = item_bounds(total, page, size)
    expected = 0 if first is None else end - first + 1
    rows = list(islice(items, expected + 1))
    if len(rows) != expected:
        raise ValueError("Page row count differs from metadata")
    return paginated_resource(rows, total, page, size, url, serialize)
