"""Batch export for illustrative compartmental research configurations."""
import csv
import hashlib
import json
import math
from itertools import product
from dataclasses import asdict
from pathlib import Path

from src.backend.pharmacokinetics.compartment import Model, trajectory
from src.cohort_simulation import cohort, sensitivity
from src.backend.simulation.sbml import write_sbml


def batch(config, output):
    cfg = json.loads(Path(config).read_text(encoding="utf-8-sig"))
    permitted = {"model", "hours", "subjects", "seed", "sweep", "reference_csv", "extra_formats"}
    if not isinstance(cfg, dict) or set(cfg) - permitted:
        raise ValueError("Unknown configuration field")
    formats = cfg.get("extra_formats", [])
    if not isinstance(formats, list) or any(fmt not in ("png", "parquet") for fmt in formats):
        raise ValueError("extra_formats accepts png and parquet")
    from importlib.util import find_spec
    for name, module in (("png", "matplotlib"), ("parquet", "pyarrow")):
        if name in formats and find_spec(module) is None:
            raise ValueError(f"Install {module} to export {name}")
    output = Path(output)
    reference = []
    if "reference_csv" in cfg:
        path = Path(config).parent / cfg["reference_csv"]
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                t, c = float(row["time_h"]), float(row["concentration_mg_l"])
                if not (math.isfinite(t) and math.isfinite(c) and c >= 0 and 0 <= t <= cfg.get("hours", 24)):
                    raise ValueError("Reference samples must be finite, nonnegative and inside the simulated interval")
                reference.append((t, c))
        if not reference:
            raise ValueError("Reference CSV is empty")
    sweep = cfg.get("sweep", {})
    if not isinstance(sweep, dict) or set(sweep) - Model.__dataclass_fields__.keys():
        raise ValueError("Unrecognized sweep parameter")
    axes = sorted(sweep)
    if any(not isinstance(sweep[k], list) or not sweep[k] for k in axes):
        raise ValueError("Sweep axes must have at least one value")
    if math.prod(len(sweep[k]) for k in axes) > 100:
        raise ValueError("At most 100 parameter combinations are supported")
    variants = [dict(zip(axes, combination)) for combination in product(*(sweep[k] for k in axes))] if sweep else []
    for variant in variants:
        Model(**(cfg["model"] | variant))
    result = export_run(cfg, output, reference)
    if variants:
        summary = []
        for index, variant in enumerate(variants):
            directory = f"sweep-{index+1:03d}"
            run = export_run(dict(cfg, model=cfg["model"] | variant), output / directory, reference)
            summary.append(dict(parameters=variant, directory=directory, sha256=run["parameter_sha256"], metrics=run["metrics"]))
        (output / "sweep.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        result["sweep"] = summary
    return result


def export_run(cfg, output, reference):
    model = Model(**cfg["model"])
    hours, n, seed = cfg.get("hours", 24), cfg.get("subjects", 50), cfg.get("seed", 1)
    values = trajectory(model, hours)
    bands = cohort(model, hours, n, seed)
    manifest = dict(model=asdict(model), hours=hours, subjects=n, seed=seed,
                    model_version="illustrative-compartment-rk4-1", variability_log_sd={"volume_l": .15, "clearance_l_h": .25})
    digest = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    rows = [(h, value, *band) for h, (value, band) in enumerate(zip(values, bands))]
    columns = ["time_h", "concentration_mg_l", "p05", "p50", "p95"]
    result = dict(manifest=manifest, parameter_sha256=digest, limitation="Synthetic research model; no clinical validation.",
                  auc_elasticity=sensitivity(model, hours, values), columns=columns, trajectory=rows)
    peak = max(values)
    result["metrics"] = dict(sampled_cmax_mg_l=peak, sampled_tmax_h=values.index(peak),
                             auc_0_end_mg_h_l=sum((a+b)/2 for a,b in zip(values, values[1:])))
    if reference:
        differences = []
        for t, observed in reference:
            low, high = math.floor(t), math.ceil(t)
            predicted = values[low] + (values[high] - values[low]) * (t-low)
            differences.append(dict(time_h=t, reference_mg_l=observed, interpolated_mg_l=predicted,
                                    residual_mg_l=predicted-observed))
        result["reference_comparison"] = dict(samples=differences, rmse_mg_l=math.sqrt(
            sum(d["residual_mg_l"]**2 for d in differences)/len(differences)),
            source=cfg["reference_csv"], method="Linear interpolation between hourly model samples")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "trajectory.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    with (output / "trajectory.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)
    peak = max(max(values), max(b[2] for b in bands)) or 1
    def points(series):
        return " ".join(f"{60+510*i/hours:.2f},{258-200*v/peak:.2f}" for i,v in series)
    envelope = points(enumerate(b[2] for b in bands)) + " " + points(reversed(list(enumerate(b[0] for b in bands))))
    median = points(enumerate(b[1] for b in bands))
    figure = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 610 320">
<rect width="610" height="320" fill="white"/><text x="60" y="28">Synthetic cohort · median and 5–95% interval</text>
<path d="M60 58V258H570" fill="none" stroke="#222"/><polygon points="{envelope}" fill="#c2dddf"/>
<polyline points="{median}" fill="none" stroke="#145761" stroke-width="2"/>
<text x="5" y="58">{peak:.3g}</text><text x="5" y="79">mg/L</text>
<text x="50" y="283">0</text><text x="510" y="283">{hours} hours</text></svg>"""
    (output / "cohort.svg").write_text(figure, encoding="utf-8")
    if "png" in cfg.get("extra_formats", []):
        from matplotlib.figure import Figure
        figure = Figure(figsize=(7.5, 4.5), layout="constrained")
        axes = figure.subplots()
        times = range(len(values))
        axes.fill_between(times, [b[0] for b in bands], [b[2] for b in bands], alpha=.25, label="5th–95th percentile")
        axes.plot(times, [b[1] for b in bands], label="Median")
        axes.set(xlabel="Time (h)", ylabel="Concentration (mg/L)", title="Illustrative synthetic cohort")
        axes.legend()
        figure.savefig(output / "cohort.png", dpi=180, metadata={"Description": digest})
    if "parquet" in cfg.get("extra_formats", []):
        import pyarrow as pa
        from pyarrow import parquet
        table = pa.table(dict(zip(columns, zip(*rows))))
        table = table.replace_schema_metadata({"parameter_sha256": digest})
        parquet.write_table(table, output / "trajectory.parquet")
    write_sbml(output / "model.sbml", model)
    return result
