# Implement atomic rescheduling of standalone pending jobs

Queue.reschedule changes availability only for pending standalone jobs using a conditional SQL update. Attempts, payload, and group state remain unchanged.
