"""Human-readable cron inventory and execution results."""
from .cli_tables import show_records

def schedule_inventory(tasks, *, color_mode=None, stream=None):
    records=[{"Task":row["name"],"Expression":row["expression"],"Timezone":row["timezone"],"Overlap lock":f'{row["overlap_seconds"]} s' if row["overlap_seconds"] is not None else "Disabled"} for row in tasks]
    show_records("Scheduled cron tasks",("Task","Expression","Timezone","Overlap lock"),records,color_mode=color_mode,stream=stream)

def schedule_results(results, *, color_mode=None, stream=None):
    labels={"ran":"Completed","failed":"Failed","skipped_condition":"Skipped (condition)","skipped_overlap":"Skipped (overlap)"}
    records=[{"Task":row["name"],"Status":labels.get(row["status"],row["status"])} for row in results]
    show_records("Scheduled task results",("Task","Status"),records,color_mode=color_mode,stream=stream)

def execution_exit_code(results):
    return int(any(row["status"]=="failed" for row in results))
