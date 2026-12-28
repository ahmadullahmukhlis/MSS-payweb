"""Check delivery channel preferences and escalation timing. Use these rule factories in FormRequest schemas."""
from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"channel", "delay"}.issubset(row):
            return None
        channel, delay = row["channel"], row["delay"]
        if type(channel) is not str or not 1 <= len(channel.strip()) <= 128:
            return None
        if type(delay) is not int or abs(delay) >= 2**63:
            return None
        if not (delay >= 0):
            return None
        result.append((channel, delay))
    return result


def immediate_primary(allowed):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return x[0][1] == 0 and x[0][0] in allowed

    return Rule(check, "Invalid immediate primary.")


def escalation_delay(gap):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(b[1] - a[1] >= gap for a, b in zip(x, x[1:]))

    return Rule(check, "Invalid escalation delay.")


def retry_spacing(minimum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        last = {}
        for channel, delay in x:
            if channel in last and delay - last[channel] < minimum:
                return False
            last[channel] = delay
        return True

    return Rule(check, "Invalid retry spacing.")


def fallback_diversity(deadline, minimum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len({c for c, t in x if t <= deadline}) >= minimum

    return Rule(check, "Invalid fallback diversity.")


def delivery_cost(costs, maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(c in costs for c, _ in x) and sum(costs[c] for c, _ in x) <= maximum

    return Rule(check, "Invalid delivery cost.")
