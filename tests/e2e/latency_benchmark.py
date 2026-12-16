#!/usr/bin/env python3
"""
tests/e2e/latency_benchmark.py - end-to-end inference latency through the public entry point
(browser path: nginx /api proxy -> PHP API -> Flask ML service -> PHP persistence).

    python tests/e2e/latency_benchmark.py --base-url http://localhost:8080 -n 50
    python tests/e2e/latency_benchmark.py --base-url http://<EC2_PUBLIC_IP> -n 50 --out paper/metrics/ec2_latency.json

Standard library only. Writes a JSON summary (mean / p50 / p95 / max in ms).
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import time
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def call(method: str, url: str, body: dict | None = None, token: str | None = None) -> dict:
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as res:
        return json.loads(res.read() or b"{}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://localhost:8080")
    ap.add_argument("-n", type=int, default=50)
    ap.add_argument("--warmup", type=int, default=3)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    api = args.base_url.rstrip("/") + "/api"

    email = f"bench-{int(time.time() * 1000)}@example.com"
    token = call("POST", f"{api}/auth/register", {"name": "Benchmark", "email": email, "password": "Bench-Pass-123"})["token"]
    with open(os.path.join(ROOT, "ml-service", "test_payload_fraud.json"), encoding="utf-8") as fh:
        features = json.load(fh)

    for _ in range(args.warmup):
        call("POST", f"{api}/predictions", {"features": features}, token)

    samples = []
    for _ in range(args.n):
        t0 = time.perf_counter()
        call("POST", f"{api}/predictions", {"features": features}, token)
        samples.append((time.perf_counter() - t0) * 1000)

    samples.sort()
    summary = {
        "target": args.base_url,
        "requests": args.n,
        "path": "nginx /api -> PHP 8.3 API -> Flask ML (68 features, 100-tree RF + Saabas) -> SQLite write",
        "mean_ms": round(statistics.mean(samples), 2),
        "p50_ms": round(statistics.median(samples), 2),
        "p95_ms": round(samples[int(0.95 * (len(samples) - 1))], 2),
        "max_ms": round(samples[-1], 2),
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    print(json.dumps(summary, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)


if __name__ == "__main__":
    main()
