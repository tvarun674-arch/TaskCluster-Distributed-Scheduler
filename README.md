# TaskCluster

Coordinate workers through a durable SQLite priority queue with unique job IDs, expiring leases, retry limits and stale completion rejection.

## Job queue

Choose submit, claim, finish or counts. To finish a job, enter its ID and the lease token returned by claim. Leases last 30 seconds.

Start with Python 3.11 or later. No third-party packages are required.

```sh
python server.py
```

Open [the dashboard](http://127.0.0.1:8080) and select **Run operation**. Set PORT to run multiple projects on separate ports. Each submission calls the same API as this example.

```sh
curl -X POST http://127.0.0.1:8080/api/run -H 'Content-Type: application/json' -d '{"action": "submit", "job": "weekly-report", "priority": "5", "token": "unused"}'
```

All fields are required strings. Invalid bodies return 400, oversized requests 413, unsupported media types 415 and operation validation errors 422. GET /health checks liveness. GET /metrics reports process-local operation counts and last latency, including queue time. Rejected counts cover operation failures after parsing.

## Container and verification

```sh
docker build -t taskcluster .
docker run --rm -p 127.0.0.1:8080:8080 -v taskcluster-data:/data taskcluster
python -m unittest -v
python -m doctest -v examples.txt
```

The container runs as UID 10001. CI runs both suites, builds the image and checks its HTTP endpoint. Integration tests use a temporary working directory.

## Operating limits

This single-process console serializes operations. Keep the unauthenticated interface on localhost and use synthetic data. Add identity, access controls and a production HTTP server before exposing it to other users. SQLite data persists in the working directory or the mounted volume.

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
