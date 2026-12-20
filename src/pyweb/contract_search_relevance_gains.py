import math
def _grades(grades):
    if not isinstance(grades,(list,tuple)) or len(grades)>10000 or any(type(g) is not int or not 0<=g<=10 for g in grades):
        raise ValueError("Invalid relevance grades")
    return grades
def cumulative_gain(grades):
    return sum(_grades(grades))
def discounted_gain(grades):
    return math.fsum((2**g-1)/math.log2(i+2) for i,g in enumerate(_grades(grades)))
def ideal_discounted_gain(grades):
    return discounted_gain(sorted(_grades(grades),reverse=True))
def normalized_discounted_gain(grades):
    ideal=ideal_discounted_gain(grades)
    return discounted_gain(grades)/ideal if ideal else 0.0
def positive_relevance_count(grades):
    return sum(g>0 for g in _grades(grades))
