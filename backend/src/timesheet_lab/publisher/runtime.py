"""Lease-bounded live settings; loss of control never strands an expired pause."""

import math
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import httpx


class Runtime:
    def __init__(self, interval=1.0, batch_size=100, url="", token_file="", clock=time.time):
        self.defaults = {"interval_seconds": interval, "batch_size": batch_size, "paused": False}
        self.clock, self.mutex = clock, threading.RLock()
        self.remote = None
        self.available = False
        self.applied = {"revision": 0, "using_defaults": True, **self.defaults}
        self.state, self.last_sent, self.broker = "starting", 0, "unknown"
        self.broker_checked_at = 0
        self.publisher_id, self.cycle_sequence, self.cycle_at = str(uuid4()), 0, 0
        self.client = None
        if url:
            parsed = urlsplit(url)
            if (
                parsed.scheme not in ("http", "https")
                or not parsed.hostname
                or parsed.username is not None
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError("Control URL requires HTTP(S) without credentials/query/fragment")
            token = Path(token_file).read_text(encoding="utf-8").strip()
            if len(token) < 32:
                raise ValueError("Publisher control token must contain at least 32 characters")
            self.client = httpx.Client(
                base_url=url.rstrip("/"), headers={"Authorization": "Bearer " + token}, timeout=1
            )

    def close(self):
        if self.client:
            self.client.close()

    def fetch(self):
        if not self.client:
            return
        try:
            response = self.client.get("/v1/publisher")
            response.raise_for_status()
            candidate = response.json()
            from timesheet_lab.demo.control_models import PublisherObservation

            # Validate the complete effective values through the same finite bounds.
            values = candidate["values"] or self.defaults
            validated = PublisherObservation(
                controller_id=candidate["controller_id"],
                applied_revision=candidate["revision"],
                using_defaults=True,
                **values,
                state="waiting",
                last_cycle_sent=0,
                db_ready=False,
                metrics_at=0,
                broker="unknown",
            )
            if not isinstance(candidate["expires_at"], (int, float)) or not math.isfinite(
                candidate["expires_at"]
            ):
                raise ValueError("Invalid publisher expiry")
            candidate["controller_id"] = str(validated.controller_id)
            candidate["revision"] = validated.applied_revision
            if candidate["values"] is not None:
                candidate["values"] = {key: getattr(validated, key) for key in self.defaults}
            with self.mutex:
                if (
                    self.remote
                    and candidate["controller_id"] == self.remote["controller_id"]
                    and candidate["revision"] < self.remote["revision"]
                ):
                    return
                self.remote = candidate
                self.available = True
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            with self.mutex:
                self.available = False

    def effective(self):
        with self.mutex:
            remote = self.remote
            active = bool(remote and remote["values"] and remote["expires_at"] > self.clock())
            return {
                "revision": remote["revision"] if remote else 0,
                "using_defaults": not active,
                **(remote["values"] if active else self.defaults),
            }

    def adopt(self):
        with self.mutex:
            self.applied = self.effective()
            return dict(self.applied)

    def changed(self):
        with self.mutex:
            return self.applied != self.effective()

    def mark(self, state, sent=None, broker=None):
        with self.mutex:
            self.state = state
            if sent is not None:
                self.last_sent = sent
                self.cycle_sequence += 1
                self.cycle_at = self.clock()
            if broker is not None:
                self.broker = broker
                self.broker_checked_at = self.clock()

    def report(self, metrics):
        if not self.client:
            return
        with self.mutex:
            if not self.remote:
                return
            payload = {
                "controller_id": self.remote["controller_id"],
                "applied_revision": self.applied["revision"],
                **{key: value for key, value in self.applied.items() if key != "revision"},
                "state": self.state,
                "last_cycle_sent": self.last_sent,
                "broker": self.broker,
                "broker_checked_at": self.broker_checked_at,
                "publisher_id": self.publisher_id,
                "cycle_sequence": self.cycle_sequence,
                "cycle_at": self.cycle_at,
                **metrics,
            }
        try:
            self.client.post("/v1/publisher/observations", json=payload).raise_for_status()
        except httpx.HTTPError:
            with self.mutex:
                self.available = False
