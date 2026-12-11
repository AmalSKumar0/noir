"""Realistic configurable Noir Lab application with healthy and defective reliability variants."""

import argparse
import http.server
import json
import os
import queue
import random
import sqlite3
import sys
import threading
import time
import tracemalloc
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

VARIANT_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "healthy_v1": {
        "description": "Bounded timeouts, capped exponential-backoff retries, cache/external fallback, clean recovery.",
        "is_defective": False,
        "known_defect_category": "none",
    },
    "defective_no_fallback": {
        "description": "Missing fallback when cache or external dependency fails/times out.",
        "is_defective": True,
        "known_defect_category": "fallback",
    },
    "defective_memory_leak": {
        "description": "Retains request trace buffers across requests (controlled memory leak).",
        "is_defective": True,
        "known_defect_category": "resource",
    },
    "defective_excessive_retries": {
        "description": "Performs excessive unthrottled retries under dependency latency, causing timeouts.",
        "is_defective": True,
        "known_defect_category": "timeout",
    },
    "defective_incomplete_recovery": {
        "description": "Circuit remains degraded after fault removal (incomplete recovery).",
        "is_defective": True,
        "known_defect_category": "recovery",
    },
    "defective_intermittent_timeout": {
        "description": "Intermittent timeout/connection failures under load or injected fault.",
        "is_defective": True,
        "known_defect_category": "network",
    },
}


class LabApplicationState:
    """In-process state for SQLite DB, simulated Redis cache, worker queue, external API, and active lab fault."""

    def __init__(self, variant: str = "healthy_v1", seed: int = 42):
        if variant not in VARIANT_DEFINITIONS:
            raise ValueError(f"Unknown lab variant '{variant}'.")
        self.variant = variant
        self.rng = random.Random(seed)
        self.lock = threading.Lock()
        self.request_count = 0
        self.error_count = 0
        self.timeout_count = 0
        self.fallback_count = 0
        self.latencies_ms: List[float] = []
        self.leak_buffer: List[bytes] = []
        self.active_fault: Optional[Dict[str, Any]] = None
        self.degraded_latch = False
        self.job_queue: queue.Queue = queue.Queue(maxsize=200)
        self.processed_jobs = 0
        self.failed_jobs = 0
        self.cache: Dict[str, Any] = {
            "featured": {"items": ["widget-a", "widget-b"], "source": "cache"},
            "rates": {"usd_eur": 0.92, "source": "cache"},
        }
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT, price REAL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER, qty INTEGER)")
            self.db.execute("INSERT OR IGNORE INTO products (id, name, price) VALUES (1, 'Relay Module', 49.0), (2, 'Chaos Probe', 99.0)")

        if not tracemalloc.is_tracing():
            tracemalloc.start()

        self._stop_worker = threading.Event()
        self._worker = threading.Thread(target=self._run_worker, daemon=True)
        self._worker.start()

    def _run_worker(self):
        while not self._stop_worker.is_set():
            try:
                job = self.job_queue.get(timeout=0.05)
            except queue.Empty:
                continue
            try:
                with self.lock:
                    fault = dict(self.active_fault) if self.active_fault else None
                if fault and fault.get("fault_type") in ("worker_delay", "cpu_stress"):
                    time.sleep(min(0.15, float(fault.get("parameters", {}).get("worker_delay_ms", 50)) / 1000.0))
                if fault and fault.get("fault_type") == "worker_termination":
                    with self.lock:
                        self.failed_jobs += 1
                    continue
                with self.lock:
                    self.processed_jobs += 1
            finally:
                self.job_queue.task_done()

    def close(self):
        self._stop_worker.set()
        self._worker.join(timeout=1.0)
        self.db.close()

    def reset_state(self):
        with self.lock:
            self.leak_buffer.clear()
            self.active_fault = None
            self.degraded_latch = False

    def memory_mb(self) -> float:
        current, _ = tracemalloc.get_traced_memory()
        return round(current / (1024.0 * 1024.0), 4)

    def apply_fault(self, fault_type: str, parameters: Dict[str, Any]):
        with self.lock:
            self.active_fault = {"fault_type": fault_type, "parameters": dict(parameters or {}), "applied_at": time.time()}
            if self.variant == "defective_incomplete_recovery":
                self.degraded_latch = True
            if fault_type == "memory_stress":
                mb = min(16, int((parameters or {}).get("memory_mb", 4)))
                self.leak_buffer.append(b"x" * (mb * 256 * 1024))

    def clear_fault(self):
        with self.lock:
            self.active_fault = None
            if self.variant != "defective_incomplete_recovery":
                self.leak_buffer.clear()

    def _simulate_dependency(self, kind: str, *, simulated_workers: int = 0) -> Dict[str, Any]:
        with self.lock:
            fault = dict(self.active_fault) if self.active_fault else None
            latched = self.degraded_latch
            self.request_count += 1

        if self.variant == "defective_memory_leak":
            # Retain ~64KB per request (bounded at 256 chunks for lab safety)
            with self.lock:
                if len(self.leak_buffer) < 256:
                    self.leak_buffer.append(b"m" * 65536)

        # Optional per-call CPU delay for the in-process campaign fixture.
        delay_ms = 2.0 + 25.0 * min(4, max(0, simulated_workers))
        dep_down = False
        timed_out = False

        if fault:
            ftype = fault["fault_type"]
            params = fault.get("parameters") or {}
            if ftype == "network_delay":
                delay_ms += min(250.0, float(params.get("latency_ms", 120)) * 0.25)
            elif ftype == "network_loss":
                loss_p = float(params.get("loss_percent", 25.0)) / 100.0
                if self.rng.random() < loss_p:
                    dep_down = True
            elif ftype == "database_unavailability" and kind == "db":
                dep_down = True
            elif ftype == "cache_unavailability" and kind == "cache":
                dep_down = True
            elif ftype in ("container_stop", "container_restart"):
                dep_down = True
            elif ftype == "cpu_stress":
                delay_ms += 25.0 * min(4, int(params.get("workers", 2)))

        if latched and self.variant == "defective_incomplete_recovery":
            delay_ms += 60.0
            dep_down = True

        if self.variant == "defective_intermittent_timeout":
            prob = 0.55 if fault else 0.30
            if self.rng.random() < prob:
                timed_out = True
                delay_ms += 80.0

        if self.variant == "defective_excessive_retries" and (fault or kind == "external"):
            # Unthrottled excessive retries amplify delay and cause timeout
            delay_ms += 90.0
            timed_out = True

        time.sleep(delay_ms / 1000.0)

        if timed_out:
            with self.lock:
                self.timeout_count += 1
            if self.variant == "healthy_v1":
                with self.lock:
                    self.fallback_count += 1
                return {"status": 200, "body": {"source": "fallback", "degraded": True, "timeout_recovered": True}, "latency_ms": delay_ms}
            with self.lock:
                self.error_count += 1
            return {"status": 504, "body": {"error": "dependency_timeout", "source": "error"}, "latency_ms": delay_ms}

        if dep_down:
            if self.variant == "healthy_v1":
                with self.lock:
                    self.fallback_count += 1
                return {"status": 200, "body": {"source": "cache", "fallback": True, "degraded": True}, "latency_ms": delay_ms}
            with self.lock:
                self.error_count += 1
            return {"status": 503, "body": {"error": f"{kind}_unavailable", "source": "error"}, "latency_ms": delay_ms}

        return {"status": 200, "body": {"source": "primary", "degraded": False}, "latency_ms": delay_ms}


def create_lab_server(variant: str = "healthy_v1", host: str = "127.0.0.1", port: int = 0, seed: int = 42):
    state = LabApplicationState(variant=variant, seed=seed)

    class Handler(http.server.BaseHTTPRequestHandler):
        def _send(self, code: int, payload: Dict[str, Any]):
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, format, *args):
            return

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/health":
                if state.variant == "defective_incomplete_recovery" and state.degraded_latch:
                    self._send(503, {"healthy": False, "variant": state.variant, "reason": "recovery_latched"})
                    return
                if state.active_fault and state.active_fault["fault_type"] == "container_stop":
                    self._send(503, {"healthy": False, "variant": state.variant, "reason": "container_stopped"})
                    return
                self._send(200, {"healthy": True, "variant": state.variant, "memory_mb": state.memory_mb()})
                return

            if path == "/metrics":
                with state.lock:
                    self._send(200, {
                        "request_count": state.request_count,
                        "error_count": state.error_count,
                        "timeout_count": state.timeout_count,
                        "fallback_count": state.fallback_count,
                        "processed_jobs": state.processed_jobs,
                        "failed_jobs": state.failed_jobs,
                        "queue_depth": state.job_queue.qsize(),
                        "memory_mb": state.memory_mb(),
                        "fault_active": state.active_fault is not None,
                    })
                return

            if path == "/products":
                res = state._simulate_dependency("db")
                if res["status"] == 200:
                    with state.lock:
                        rows = state.db.execute("SELECT id, name, price FROM products").fetchall()
                    res["body"]["products"] = [{"id": r[0], "name": r[1], "price": r[2]} for r in rows]
                self._send(res["status"], res["body"])
                return

            if path.startswith("/cache/"):
                key = path.split("/cache/", 1)[1] or "featured"
                res = state._simulate_dependency("cache")
                if res["status"] == 200:
                    res["body"]["value"] = state.cache.get(key, {"default": True})
                self._send(res["status"], res["body"])
                return

            if path == "/external":
                res = state._simulate_dependency("external")
                self._send(res["status"], res["body"])
                return

            self._send(404, {"error": "not_found"})

        def do_POST(self):
            path = urlparse(self.path).path
            length = int(self.headers.get("Content-Length", "0") or 0)
            body = {}
            if length > 0:
                try:
                    body = json.loads(self.rfile.read(length).decode("utf-8"))
                except ValueError:
                    body = {}

            if path == "/orders":
                res = state._simulate_dependency("db")
                if res["status"] == 200:
                    with state.lock, state.db:
                        cur = state.db.execute("INSERT INTO orders (product_id, qty) VALUES (?, ?)", (int(body.get("product_id", 1)), int(body.get("qty", 1))))
                        res["body"]["order_id"] = cur.lastrowid
                self._send(res["status"], res["body"])
                return

            if path == "/jobs":
                try:
                    state.job_queue.put_nowait(body or {"job": "sync"})
                    self._send(202, {"queued": True, "queue_depth": state.job_queue.qsize()})
                except queue.Full:
                    self._send(503, {"error": "queue_full"})
                return

            if path == "/__lab/fault":
                state.apply_fault(str(body.get("fault_type") or "network_delay"), body.get("parameters") or {})
                self._send(200, {"fault_applied": True, "active_fault": state.active_fault})
                return

            if path == "/__lab/fault/clear":
                state.clear_fault()
                self._send(200, {"fault_cleared": True, "degraded_latch": state.degraded_latch})
                return

            if path == "/__lab/reset":
                state.reset_state()
                self._send(200, {"reset": True})
                return

            self._send(404, {"error": "not_found"})

    server = http.server.ThreadingHTTPServer((host, port), Handler)
    return server, state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Noir Lab application variant.")
    parser.add_argument("--variant", default="healthy_v1", choices=sorted(VARIANT_DEFINITIONS.keys()))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8091)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    srv, st = create_lab_server(variant=args.variant, host=args.host, port=args.port, seed=args.seed)
    print(f"Noir Lab '{args.variant}' listening on http://{args.host}:{srv.server_address[1]}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.shutdown()
        st.close()
