"""Validate ordered approval steps and independent reviewers. Use these rule factories in FormRequest schemas."""
from .validation import Rule


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    result = []
    for row in value:
        if type(row) is not dict or not {"reviewer", "stage"}.issubset(row):
            return None
        reviewer, stage = row["reviewer"], row["stage"]
        if type(reviewer) is not str or not 1 <= len(reviewer.strip()) <= 128:
            return None
        if type(stage) is not int or abs(stage) >= 2**63:
            return None
        if not (stage > 0):
            return None
        result.append((reviewer, stage))
    return result


def continuous_stages():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sorted(set(n for _, n in x)) == list(range(1, len(set(n for _, n in x)) + 1))

    return Rule(check, "Invalid continuous stages.")


def independent_stages():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        assigned = dict(x)
        return all(assigned[r] == step for r, step in x)

    return Rule(check, "Invalid independent stages.")


def stage_quorum(required):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(len({r for r, s in x if s == step}) >= n for step, n in required.items())

    return Rule(check, "Invalid stage quorum.")


def department_mix(teams, minimum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(len({teams[r] for r, s in x if s == stage and r in teams}) >= minimum for stage in {n for _, n in x})

    return Rule(check, "Invalid department mix.")


def final_signoff(authorized):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        last = max(n for _, n in x)
        return all(r in authorized for r, n in x if n == last)

    return Rule(check, "Invalid final signoff.")
