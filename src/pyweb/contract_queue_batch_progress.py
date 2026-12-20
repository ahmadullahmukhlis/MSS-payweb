def _validate(total,success,failed,cancelled):
    if any(type(v) is not int or not 0<=v<2**63 for v in (total,success,failed,cancelled)) or success+failed+cancelled>total:
        raise ValueError("Invalid batch counts")

def batch_finished(total,success,failed,cancelled=0):
    _validate(total,success,failed,cancelled)
    return success+failed+cancelled

def batch_remaining(total,success,failed,cancelled=0):
    return total-batch_finished(total,success,failed,cancelled)

def batch_progress(total,success,failed,cancelled=0):
    finished=batch_finished(total,success,failed,cancelled)
    return finished/total if total else 1.0

def batch_succeeded(total,success,failed,cancelled=0):
    return batch_finished(total,success,failed,cancelled)==total and success==total

def batch_status(total,success,failed,cancelled=0):
    if batch_remaining(total,success,failed,cancelled):
        return "running"
    return "failed" if failed else "cancelled" if cancelled else "completed"
