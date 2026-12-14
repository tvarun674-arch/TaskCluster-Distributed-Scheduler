"""Coordinate workers through a durable SQLite priority queue with unique job IDs, expiring leases, retry limits and stale completion rejection."""

import sqlite3
import time
import uuid


class Queue:
    def __init__(self, path, clock=time.time):
        self.clock = clock
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS jobs(
            id TEXT PRIMARY KEY, priority INTEGER, remaining INTEGER,
            state TEXT, deadline REAL, token TEXT)""")

    def submit(self, job, priority=0, attempts=3):
        if attempts < 1:
            raise ValueError("Invalid attempts")
        with self.db:
            return self.db.execute(
                "INSERT OR IGNORE INTO jobs VALUES(?,?,?,'ready',0,NULL)",
                (job, priority, attempts)).rowcount

    def claim(self, lease=30):
        if lease <= 0:
            raise ValueError("Invalid lease")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            now = self.clock()
            self.db.execute("""UPDATE jobs SET state=CASE WHEN remaining=0
                THEN 'dead' ELSE 'ready' END WHERE state='running' AND deadline<=?""",
                (now,))
            row = self.db.execute("""SELECT id FROM jobs WHERE state='ready'
                ORDER BY priority DESC, rowid LIMIT 1""").fetchone()
            if row:
                token = uuid.uuid4().hex
                self.db.execute("""UPDATE jobs SET state='running',remaining=remaining-1,
                    deadline=?,token=? WHERE id=?""", (now+lease, token, row[0]))
                return row[0], token

    def finish(self, job, token):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            return self.db.execute("""UPDATE jobs SET state='done'
                WHERE id=? AND token=? AND state='running' AND deadline>?""",
                (job, token, self.clock())).rowcount

    def counts(self):
        return dict(self.db.execute("SELECT state,count(*) FROM jobs GROUP BY state"))
