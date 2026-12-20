"""Opt-in human-readable queue dashboards, preserving legacy JSON defaults."""
from datetime import datetime, timezone
from .cli_tables import show_records

def timestamp(value):
    if value is None:
        return "-"
    return datetime.fromtimestamp(value, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

def stats_table(stats, *, color_mode=None, stream=None):
    records=[{"Metric":key,"Value":value} for key,value in sorted(stats.items())]
    show_records("Queue statistics",("Metric","Value"),records,color_mode=color_mode,stream=stream)

def workers_table(workers, *, color_mode=None, stream=None):
    records=[{"Worker":row["id"],"State":row["state"],"Pause requested":"Yes" if row["pause_requested"] else "No","Last seen":timestamp(row["last_seen"])} for row in workers]
    show_records("Queue workers",("Worker","State","Pause requested","Last seen"),records,color_mode=color_mode,stream=stream)
