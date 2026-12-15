# Expose scoped feature decisions with eligibility and rollout reasons

Features.decisions returns an enabled flag and a reason for each requested feature. It retains the existing precedence of eligibility, persistent assignment, then rollout, and snapshot retains its boolean mapping contract.
