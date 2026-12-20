import math
def _values(values):
    if not isinstance(values,(list,tuple)) or not 1<=len(values)<=10000 or any(type(v) not in (int,float) or not -1e100<=v<=1e100 for v in values):
        raise ValueError("Invalid observations")
    return values
def population_mean(values):
    values=_values(values)
    return math.fsum(values)/len(values)
def population_variance(values):
    mean=population_mean(values)
    return math.fsum((v-mean)**2 for v in values)/len(values)
def population_stddev(values):
    return math.sqrt(population_variance(values))
def standardized_values(values):
    mean=population_mean(values)
    sd=population_stddev(values)
    return tuple((v-mean)/sd if sd else 0.0 for v in values)
def coefficient_of_variation(values):
    mean=population_mean(values)
    return population_stddev(values)/abs(mean) if mean else None
