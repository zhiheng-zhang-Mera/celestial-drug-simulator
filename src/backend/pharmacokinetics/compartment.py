"""Illustrative oral PK using amount states (mg) and elapsed time (hours)."""
import math
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Model:
    dose_mg: float = 10
    volume_l: float = 10
    clearance_l_h: float = 1
    absorption_h: float = 1
    bioavailability: float = 1
    peripheral_l: float = 10
    exchange_l_h: float = 0
    vmax_mg_h: float = 0
    km_mg_l: float = 1
    infusion_h: float = 0

    def __post_init__(self):
        for key, value in asdict(self).items():
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{key} must be finite and nonnegative")
        if min(self.dose_mg, self.volume_l, self.peripheral_l, self.km_mg_l) <= 0 or self.bioavailability > 1:
            raise ValueError("Invalid amount, volume, Michaelis constant, or bioavailability")
        if not self.infusion_h and not self.absorption_h:
            raise ValueError("Specify nonzero absorption or input duration")


def trajectory(model, hours):
    if type(hours) is not int or not 1 <= hours <= 168:
        raise ValueError("hours must be an integer from 1 to 168")
    p = model
    available = p.dose_mg * p.bioavailability
    gut, central, peripheral = (0 if p.infusion_h else available), 0., 0.
    fastest = max(p.absorption_h, (p.clearance_l_h + p.exchange_l_h + p.vmax_mg_h / p.km_mg_l) / p.volume_l,
                  p.exchange_l_h / p.peripheral_l)
    steps = max(8, math.ceil(fastest * 5))
    if steps > 256:
        raise ValueError("Parameters exceed the supported numerical range")

    def rates(state, input_rate):
        gut, central, peripheral = state
        c = central / p.volume_l
        exchange = p.exchange_l_h * (c - peripheral / p.peripheral_l)
        elimination = p.clearance_l_h * c + p.vmax_mg_h * c / (p.km_mg_l + c)
        return (-p.absorption_h * gut, p.absorption_h * gut + input_rate - exchange - elimination, exchange)

    state = (gut, central, peripheral)
    result = [0.]
    for hour in range(hours):
        points = [hour + step / steps for step in range(steps + 1)]
        if hour < p.infusion_h < hour + 1:
            points = sorted(set(points + [p.infusion_h]))
        for start, end in zip(points, points[1:]):
            dt = end - start
            feed = available / p.infusion_h if start < p.infusion_h else 0.
            stages = [rates(state, feed)]
            for fraction in (0.5, 0.5, 1.):
                intermediate = [a + dt * fraction * b for a, b in zip(state, stages[-1])]
                stages.append(rates(intermediate, feed))
            state = tuple(a + dt * (k1 + 2*k2 + 2*k3 + k4)/6
                          for a, (k1, k2, k3, k4) in zip(state, zip(*stages)))
        result.append(state[1] / p.volume_l)
    return result
