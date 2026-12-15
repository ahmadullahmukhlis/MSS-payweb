# Add delayed registered job backlog telemetry

Queue.delayed_count reports pending registered jobs whose availability is strictly after the current time; cancelled and ready jobs are excluded.
