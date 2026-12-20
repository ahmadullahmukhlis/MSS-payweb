"""Project safe public Problem extensions without changing the original."""
from collections.abc import Mapping
from math import isfinite
from .structured_errors import Problem


def public_problem(problem, *, allowed, max_items=32, max_text=256):
    if not isinstance(problem, Problem):
        raise TypeError("Expected Problem")
    if type(max_items) is not int or not 0 <= max_items <= 100:
        raise ValueError("Invalid extension limit")
    if type(max_text) is not int or not 1 <= max_text <= 4096:
        raise ValueError("Invalid text limit")
    permitted = frozenset(allowed)
    if len(permitted) > max_items or any(not isinstance(k, str) or not k for k in permitted):
        raise ValueError("Invalid extension policy")
    if not isinstance(problem.extensions, Mapping):
        raise TypeError("Expected extension mapping")
    selected = {}
    for key in sorted(permitted):
        if key not in problem.extensions:
            continue
        value = problem.extensions[key]
        if type(value) is str:
            if len(value.encode("utf-8")) > max_text:
                raise ValueError("Extension text too long")
        elif type(value) is float:
            if not isfinite(value):
                raise ValueError("Nonfinite extension")
        elif type(value) is int:
            if abs(value) > 2**53 - 1:
                raise ValueError("Extension integer outside JSON safe range")
        elif value is not None and type(value) is not bool:
            raise TypeError("Only public scalar extensions supported")
        selected[key] = value
    return Problem(problem.status, problem.title, problem.detail, problem.type,
                   problem.instance, selected)
