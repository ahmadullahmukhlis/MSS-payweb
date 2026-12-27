"""Query packed flags for inclusion, exclusion, unknown bits, masked values and paired changes. Operations return a new scoped Query and never execute it."""

from .orm_tools import column

def _bits(query, field, mask):
    if type(mask) is not int or not 0 < mask < 2 ** 63:
        raise ValueError("Expected positive signed 64-bit mask")
    return column(query.model, field).bitwise_and(mask)



def all_flags(query, field, mask):
    return query.filter(_bits(query, field, mask) == mask)


def no_flags(query, field, mask):
    return query.filter(_bits(query, field, mask) == 0)


def unknown_flags(query, field, known):
    return query.filter(_bits(query, field, known) != column(query.model, field))


def masked_value(query, field, mask, value):
    bits = _bits(query, field, mask)
    if type(value) is not int or value & mask != value:
        raise ValueError("Value exceeds mask")
    return query.filter(bits == value)


def changed_flags(query, before, after, mask):
    return query.filter(_bits(query, before, mask) != _bits(query, after, mask))
