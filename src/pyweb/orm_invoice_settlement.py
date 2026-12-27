"""Filter billed and settled minor units by outstanding balances, excess credits, recovery ratio, partial payments and reversals. Operations return a new scoped Query and never execute it."""

from .orm_tools import column




def outstanding(query, left, right, minimum):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a > b, a - b >= minimum, b >= 0)


def excess_credit(query, left, right, minimum):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a >= 0, b > a, b - a >= minimum)


def recovered(query, left, right, fraction):
    a, b = column(query.model, left), column(query.model, right)
    if not 0 <= fraction <= 1:
        raise ValueError("Invalid recovery threshold")
    return query.filter(a > 0, b >= a * fraction)


def partial(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a > 0, b > 0, b < a)


def net_reversal(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a >= 0, b < 0)
