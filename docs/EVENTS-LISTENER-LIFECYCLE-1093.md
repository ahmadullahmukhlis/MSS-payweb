# Implement synchronous event listener removal and snapshot dispatch

Events.forget removes exact callable registrations or an entire event. Dispatch snapshots listeners so modifications during callbacks apply to later dispatches.
