"""Hourly residual amount under an explicit first-order illustrative model."""
import math
from datetime import datetime, timedelta


def logged_residual(events, end, hours=24):
    if hours not in range(24, 169) or end.utcoffset() is None:
        raise ValueError("Specify a timezone-aware end and 24–168 hours")
    included = []
    for event in events:
        dose = event.get("planned_dose_mg")
        half = event.get("model_half_life_h")
        if event["status"] != "taken" or not dose or not half:
            continue
        dose, half = float(dose), float(half)
        if math.isfinite(dose) and math.isfinite(half) and dose > 0 and half > 0:
            included.append((event["compound_id"], datetime.fromisoformat(event["timestamp"]), dose, half))
    timeline = []
    for offset in range(hours + 1):
        instant = end - timedelta(hours=hours-offset)
        by_compound = {}
        for compound, recorded, dose, half in included:
            if recorded <= instant:
                elapsed = (instant-recorded).total_seconds()/3600
                by_compound[compound] = by_compound.get(compound, 0.) + dose * 2**(-elapsed/half)
        timeline.append((instant, by_compound))
    return timeline
