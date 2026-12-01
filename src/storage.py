"""Encrypted daily records in the existing per-user research database."""
import ctypes
import hashlib
import json
import math
from contextlib import closing
from ctypes import wintypes
from datetime import datetime, timezone

from src.infrastructure.persistence.connection import connect

LABS = {"ALT (U/L)", "AST (U/L)", "eGFR (mL/min/1.73m²)", "Weight (kg)", "Body fat (%)", "Resting HR (bpm)"}


class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_ubyte))]


def _protect(data, decrypt=False):
    buffer = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    source, target = Blob(len(data), buffer), Blob()
    api = ctypes.windll.crypt32
    transform = api.CryptUnprotectData if decrypt else api.CryptProtectData
    if not transform(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target)):
        raise ctypes.WinError()
    try:
        return ctypes.string_at(target.data, target.size)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(target.data, ctypes.c_void_p))


def _encode(value):
    return _protect(json.dumps(value, ensure_ascii=False, allow_nan=False).encode())


def _decode(value):
    return json.loads(_protect(value, decrypt=True))


def save_state(key, value):
    with closing(connect()) as db, db:
        db.execute("INSERT OR REPLACE INTO dashboard_state VALUES (?,?)", (key, _encode(value)))


def load_state(key, default=None):
    with closing(connect()) as db:
        row = db.execute("SELECT payload FROM dashboard_state WHERE key=?", (key,)).fetchone()
    return _decode(row[0]) if row else default


def timestamp(value):
    instant = datetime.fromisoformat(value)
    if instant.utcoffset() is None:
        raise ValueError("Timestamp must include UTC offset")
    return instant.astimezone(timezone.utc).isoformat()


def log_dose(compound_id, when, status="taken"):
    if not compound_id.strip() or status not in ("taken", "missed"):
        raise ValueError("Invalid dose entry")
    stamp = timestamp(when)
    payload = dict(compound_id=compound_id, timestamp=stamp, status=status)
    regimen = load_state("regimen", [])
    selected = next((row for row in regimen if (row.get("compound_id") or row["name"]) == compound_id), {})
    payload.update(planned_dose_mg=selected.get("dose_mg"), model_half_life_h=selected.get("half_life_h"))
    key = hashlib.sha256(json.dumps([compound_id, stamp]).encode()).hexdigest()
    with closing(connect()) as db, db:
        db.execute("INSERT OR IGNORE INTO dose_logs VALUES (?,?)", (key, _encode(payload)))


def log_lab(marker, amount, when):
    if marker not in LABS or not math.isfinite(amount) or amount < 0:
        raise ValueError("Invalid biomarker or measurement")
    with closing(connect()) as db, db:
        db.execute("INSERT INTO biomarker_logs(payload) VALUES (?)",
                   (_encode(dict(marker=marker, amount=amount, timestamp=timestamp(when))),))


def records(table):
    if table not in {"dose_logs", "biomarker_logs", "research_runs"}:
        raise ValueError("Unknown record type")
    with closing(connect()) as db:
        return [_decode(row[0]) for row in db.execute(f"SELECT payload FROM {table}")]


def save_run(run):
    with closing(connect()) as db, db:
        db.execute("INSERT INTO research_runs(payload) VALUES (?)", (_encode(run),))
