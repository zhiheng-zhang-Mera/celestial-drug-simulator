"""Publish user-selected local daily reminder times for Celestial Butler."""
import json
import os
import tempfile
from datetime import time
from pathlib import Path


def publish(reminders):
    for reminder in reminders:
        if time.fromisoformat(reminder["time"]).strftime("%H:%M") != reminder["time"]:
            raise ValueError("Use a 24-hour HH:MM time")
    directory = Path(os.environ["LOCALAPPDATA"]) / "Celestial" / "shared"
    directory.mkdir(parents=True, exist_ok=True)
    path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=directory, encoding="utf-8", delete=False) as stream:
            path = Path(stream.name)
            json.dump(dict(schema_version=1, reminders=reminders), stream, ensure_ascii=False)
        path.replace(directory / "regimen_schedule.json")
    finally:
        if path is not None:
            path.unlink(missing_ok=True)


def prune(regimen):
    from src.storage import load_state, save_state
    active = {row.get("compound_id") or row["name"]: row["name"] for row in regimen}
    previous = load_state("reminders", [])
    current = [dict(row, name=active[row["compound_id"]]) for row in previous if row["compound_id"] in active]
    if current != previous:
        publish(current)
        save_state("reminders", current)
