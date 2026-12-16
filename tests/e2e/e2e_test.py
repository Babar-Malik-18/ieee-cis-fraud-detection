#!/usr/bin/env python3
"""
tests/e2e/e2e_test.py - full-stack end-to-end quality gate.

Runs against a live Docker Compose stack and exercises every tier through the
public entry point (Angular nginx -> PHP API -> Python ML service):

  UI assets · health/integration · CORS · registration/login · catalog listing
  and details · research inference (manual + catalog) · result submission and
  history · analyst decisions · stats · logout/session revocation · validation.

Usage:
    python tests/e2e/e2e_test.py --base-url http://localhost:8080 --php-url http://localhost:8000

Exit code is non-zero when any assertion fails (used to block deployment in CI).
Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PASSED: list[str] = []
FAILED: list[str] = []


class Response:
    def __init__(self, status: int, body: bytes, headers: dict[str, str]):
        self.status = status
        self.raw = body
        self.headers = {k.lower(): v for k, v in headers.items()}

    def json(self) -> Any:
        return json.loads(self.raw.decode("utf-8")) if self.raw else None


def request(method: str, url: str, body: Any = None, token: str | None = None, headers: dict[str, str] | None = None) -> Response:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/json")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            return Response(res.status, res.read(), dict(res.headers))
    except urllib.error.HTTPError as err:
        return Response(err.code, err.read(), dict(err.headers))


def check(name: str, condition: bool, detail: Any = "") -> None:
    if condition:
        PASSED.append(name)
        print(f"  PASS  {name}")
    else:
        FAILED.append(name)
        print(f"  FAIL  {name}  -> {str(detail)[:400]}")


def wait_for_stack(api: str, timeout: int) -> None:
    deadline = time.time() + timeout
    last: Any = None
    while time.time() < deadline:
        try:
            res = request("GET", f"{api}/health")
            last = res.json()
            if res.status == 200 and last.get("status") == "ok":
                return
        except Exception as exc:  # noqa: BLE001 - keep polling until the stack is up
            last = exc
        time.sleep(3)
    print(f"Stack not healthy after {timeout}s: {last}")
    sys.exit(2)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default=os.environ.get("E2E_BASE_URL", "http://localhost:8080"))
    parser.add_argument("--php-url", default=os.environ.get("E2E_PHP_URL", "http://localhost:8000"))
    parser.add_argument("--origin", default=os.environ.get("E2E_ORIGIN", "http://localhost:8080"))
    parser.add_argument("--wait", type=int, default=180)
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    api = f"{base}/api"
    php_api = f"{args.php_url.rstrip('/')}/api"

    print(f"E2E target: UI {base} | PHP direct {php_api}")
    wait_for_stack(api, args.wait)

    with open(os.path.join(ROOT, "ml-service", "test_payload.json"), encoding="utf-8") as fh:
        authentic_features = json.load(fh)
    with open(os.path.join(ROOT, "ml-service", "test_payload_fraud.json"), encoding="utf-8") as fh:
        fraud_features = json.load(fh)

    print("\n[1] Frontend (Angular on nginx)")
    index = request("GET", f"{base}/")
    check("UI index.html served", index.status == 200 and b"<app-root>" in index.raw, index.status)
    env = request("GET", f"{base}/env.js")
    check("runtime env.js generated", env.status == 200 and b"__APP_CONFIG__" in env.raw, env.raw[:120])

    print("\n[2] Health & service integration (UI -> PHP -> ML)")
    health = request("GET", f"{api}/health").json()
    check("PHP API healthy", health.get("status") == "ok", health)
    check("SQLite database ok", health.get("database") == "ok", health)
    check("catalog seeded from dataset", (health.get("catalog_records") or 0) >= 200, health)
    check("ML model loaded via PHP", health.get("ml_service", {}).get("model_loaded") is True, health)
    check("ML model is the Random Forest", health.get("ml_service", {}).get("model_type") == "RandomForestClassifier", health)

    print("\n[3] CORS across container boundary (browser -> PHP directly)")
    pre = request("OPTIONS", f"{php_api}/predictions", headers={"Origin": args.origin, "Access-Control-Request-Method": "POST"})
    check("preflight 204", pre.status == 204, pre.status)
    check("preflight echoes allowed origin", pre.headers.get("access-control-allow-origin") == args.origin, pre.headers)
    check("preflight allows Authorization header", "Authorization" in pre.headers.get("access-control-allow-headers", ""), pre.headers)
    evil = request("GET", f"{php_api}/health", headers={"Origin": "https://evil.example"})
    check("unknown origin gets no CORS grant", "access-control-allow-origin" not in evil.headers, evil.headers)

    print("\n[4] User registration & login")
    email = f"e2e-{int(time.time() * 1000)}@example.com"
    password = "E2e-Str0ng-Pass"
    reg = request("POST", f"{api}/auth/register", {"name": "E2E Analyst", "email": email, "password": password})
    check("register 201", reg.status == 201, reg.raw)
    dup = request("POST", f"{api}/auth/register", {"name": "Dup", "email": email, "password": password})
    check("duplicate email 409", dup.status == 409, dup.raw)
    weak = request("POST", f"{api}/auth/register", {"name": "", "email": "bad", "password": "x"})
    check("invalid registration 422", weak.status == 422, weak.raw)
    bad = request("POST", f"{api}/auth/login", {"email": email, "password": "wrong-password"})
    check("wrong password 401", bad.status == 401, bad.raw)
    login = request("POST", f"{api}/auth/login", {"email": email, "password": password})
    token = (login.json() or {}).get("token", "")
    check("login 200 + token", login.status == 200 and len(token) == 64, login.raw)
    me = request("GET", f"{api}/auth/me", token=token).json()
    check("me returns current user", me.get("user", {}).get("email") == email, me)
    check("protected endpoint rejects anonymous", request("GET", f"{api}/predictions").status == 401)

    print("\n[5] Record/catalog listing & details")
    page = request("GET", f"{api}/transactions?per_page=5&label=fraud").json()
    check("catalog page of 5 fraud records", len(page.get("data", [])) == 5 and all(r["label"] == "FRAUD" for r in page["data"]), page)
    check("catalog pagination metadata", page.get("meta", {}).get("total", 0) > 5, page.get("meta"))
    fraud_record_id = page["data"][0]["id"]
    detail = request("GET", f"{api}/transactions/{fraud_record_id}").json().get("data", {})
    check("detail exposes 68 model features", len(detail.get("features", {})) == 68, len(detail.get("features", {})))
    check("detail never leaks target label as feature", "is_fraud" not in detail.get("features", {}), list(detail.get("features", {}))[:5])
    check("missing record 404", request("GET", f"{api}/transactions/9999999").status == 404)

    print("\n[6] Research inference & result submission")
    t0 = time.time()
    ok = request("POST", f"{api}/predictions", {"features": authentic_features}, token=token)
    latency_ms = (time.time() - t0) * 1000
    okd = (ok.json() or {}).get("data", {})
    check("authentic sample -> 201 stored", ok.status == 201 and okd.get("id"), ok.raw[:300])
    check("authentic sample predicted AUTHENTIC", okd.get("prediction") == "AUTHENTIC", okd.get("prediction"))
    check("explanation + recommendations returned", bool(okd.get("result", {}).get("explanation")) and bool(okd.get("result", {}).get("recommendations")), okd.get("result", {}).keys())

    fr = request("POST", f"{api}/predictions", {"features": {**fraud_features, "is_fraud": 1}}, token=token)
    frd = (fr.json() or {}).get("data", {})
    check("fraud sample predicted FRAUD", fr.status == 201 and frd.get("prediction") == "FRAUD", frd.get("prediction"))
    check("fraud sample high/critical risk", frd.get("risk_level") in ("HIGH", "CRITICAL"), frd.get("risk_level"))
    check("target column stripped before inference", "is_fraud" not in frd.get("input", {}), list(frd.get("input", {}))[:3])

    cat = request("POST", f"{api}/predictions", {"transaction_ref": fraud_record_id}, token=token)
    catd = (cat.json() or {}).get("data", {})
    check("catalog record inference stored with ground truth", cat.status == 201 and catd.get("ground_truth") == "FRAUD", catd)

    invalid = request("POST", f"{api}/predictions", {"features": {"transaction_amt": -5}}, token=token)
    check("invalid features rejected 422", invalid.status == 422, invalid.raw)

    print("\n[7] History, decisions & stats")
    history = request("GET", f"{api}/predictions", token=token).json().get("data", [])
    check("history lists 3 submitted results", len(history) == 3, len(history))
    decided = request("PATCH", f"{api}/predictions/{frd.get('id')}/decision", {"decision": "BLOCKED", "note": "E2E confirmed"}, token=token)
    check("decision recorded", decided.status == 200 and decided.json()["data"]["decision"] == "BLOCKED", decided.raw[:300])
    stats = request("GET", f"{api}/stats", token=token).json()
    check("stats reflect submissions", stats.get("predictions", {}).get("total") == 3 and stats["predictions"]["decided"] == 1, stats)
    page2 = request("GET", f"{api}/predictions?per_page=2&page=2", token=token).json()
    check("history is paginated", len(page2.get("data", [])) == 1 and page2.get("meta", {}).get("pages") == 2, page2.get("meta"))
    pending = request("GET", f"{api}/predictions?decision=pending", token=token).json()
    check("history filters by decision", pending.get("meta", {}).get("total") == 2, pending.get("meta"))

    print("\n[8] Logout")
    check("logout 204", request("POST", f"{api}/auth/logout", token=token).status == 204)
    check("revoked token rejected", request("GET", f"{api}/predictions", token=token).status == 401)

    print(f"\nInference latency (UI proxy -> PHP -> ML, single request): {latency_ms:.0f} ms")
    print(f"\nRESULT: {len(PASSED)} passed, {len(FAILED)} failed")
    if FAILED:
        print("Failed checks: " + ", ".join(FAILED))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
