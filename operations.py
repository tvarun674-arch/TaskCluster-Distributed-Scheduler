"""Job queue|Run operation|Choose submit, claim, finish or counts. To finish a job, enter its ID and the lease token returned by claim. Leases last 30 seconds."""
from contextlib import closing
from scheduler import Queue

DEFAULTS = dict(action="submit", job="weekly-report", priority="5", token="unused")


def execute(action, job, priority, token):
    queue = Queue("jobs.db")
    with closing(queue.db):
        if action == "submit":
            result = {"inserted": queue.submit(job, int(priority))}
        elif action == "claim":
            row = queue.claim()
            result = {"lease": dict(zip(("job", "token"), row)) if row else None}
        elif action == "finish":
            result = {"completed": queue.finish(job, token)}
        elif action == "counts":
            result = {}
        else:
            raise ValueError("Unknown operation")
        return dict(result, counts=queue.counts())
