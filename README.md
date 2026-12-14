# TaskCluster

Coordinate workers through a durable SQLite priority queue with unique job IDs, expiring leases, retry limits and stale completion rejection.

## Run the examples and tests

Python 3.11+ with the standard library. From the repository root run

```sh
python -m doctest -v examples.txt
```

## Example session

```pycon
>>> from scheduler import *
>>> now = 0
>>> q = Queue(":memory:", lambda: now)
>>> q.submit("daily"), q.submit("urgent", 9), q.submit("daily")
(1, 1, 0)
>>> job, old = q.claim()
>>> job
'urgent'
>>> now = 31
>>> job, new = q.claim()
>>> q.finish(job, old), q.finish(job, new)
(0, 1)
>>> q.counts()
{'done': 1, 'ready': 1}
```

## Design and limits

Use one connection per worker and a shared local database file. Delivery is at least once. Make side effects idempotent. A claim sweeps expired final attempts into the dead-letter state.

This standalone engineering demo runs without a Salesforce org.
