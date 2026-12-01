"""Seeded synthetic cohort with explicit clearance and volume variability."""
import math
import random
from dataclasses import replace
from src.backend.pharmacokinetics.compartment import trajectory


def cohort(model, hours, n, seed):
    if type(n) is not int or not 50 <= n <= 1000 or type(seed) is not int:
        raise ValueError("Specify integer seed and 50–1000 subjects")
    rng = random.Random(seed)
    curves = []
    for _ in range(n):
        sampled = replace(model, volume_l=model.volume_l * rng.lognormvariate(0, .15),
                          clearance_l_h=model.clearance_l_h * rng.lognormvariate(0, .25))
        curves.append(trajectory(sampled, hours))
    bands = []
    for column in zip(*curves):
        values = sorted(column)
        def percentile(p):
            at = (n - 1) * p
            return values[math.floor(at)] + (values[math.ceil(at)] - values[math.floor(at)]) * (at % 1)
        bands.append(tuple(percentile(p) for p in (.05, .50, .95)))
    return bands


def sensitivity(model, hours, reference):
    def area(values):
        return sum((a+b)/2 for a, b in zip(values, values[1:]))
    baseline = area(reference)
    ranking = {}
    for key in ("volume_l", "clearance_l_h", "absorption_h", "exchange_l_h", "vmax_mg_h"):
        value = getattr(model, key)
        if baseline and value:
            shifted = trajectory(replace(model, **{key: value * 1.01}), hours)
            ranking[key] = (area(shifted) / baseline - 1) / .01
    return dict(sorted(ranking.items(), key=lambda row: -abs(row[1])))
