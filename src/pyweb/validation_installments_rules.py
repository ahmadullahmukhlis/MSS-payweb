"""Check installment totals, rounding, balloon payments, minimums and front loading. Use the returned Rule objects in FormRequest field lists."""

from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 1000:
        return None
    if not all(type(n) is int and abs(n) < 2**63 and (n > 0) for n in value):
        return None
    return value


def principal(total):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return sum(item) == total

    return Rule(check, "Invalid principal.")


def even_split():
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return max(item) - min(item) <= 1

    return Rule(check, "Invalid even split.")


def balloon_limit(percent):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return len(item) >= 2 and item[-1] * 100 <= sum(item) * percent

    return Rule(check, "Invalid balloon limit.")


def minimum_except_final(minimum):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return all(n >= minimum for n in item[:-1])

    return Rule(check, "Invalid minimum except final.")


def upfront_share(periods, percent):
    def check(value, _data):
        item = _parse(value)
        if item is None:
            return False
        return len(item) >= periods and 100 * sum(item[:periods]) >= percent * sum(item)

    return Rule(check, "Invalid upfront share.")
