"""Check bounded offset pagination requests against server-provided totals. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from .pagination_offset_contract import PageWindow, page_offset, page_count


def _parse(value):
    if not isinstance(value, dict) or set(value) != {"page", "size"}:
        return None
    try:
        return PageWindow(0, value["page"], value["size"])
    except ValueError:
        return None


def page_exists(total):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return x.page <= max(1, page_count(PageWindow(total, x.page, x.size)))

    return Rule(check, "Invalid page exists.")


def max_scan(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return page_offset(x) + x.size <= maximum

    return Rule(check, "Invalid max scan.")


def page_choices(allowed, offset_limit):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return x.size in allowed and page_offset(x) <= offset_limit

    return Rule(check, "Invalid page choices.")


def complete_page(total):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return page_offset(x) + x.size <= total

    return Rule(check, "Invalid complete page.")


def contains_index(index):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return page_offset(x) <= index < page_offset(x) + x.size

    return Rule(check, "Invalid contains index.")
