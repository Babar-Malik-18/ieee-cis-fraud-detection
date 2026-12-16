# REST API reference

The browser talks only to the **PHP API** (`backend-php/`). The PHP API calls the **ML service** (`ml-service/`) over the private Compose network; the ML service publishes no port.

| Environment | Base URL |
|---|---|
| Docker Compose (via nginx) | `http://localhost:8080/api` |
| EC2 with TLS overlay | `https://<ip-with-dashes>.sslip.io/api` |
| PHP container directly (diagnostics) | `http://127.0.0.1:8000/api` |
| `ng serve` dev server | `http://localhost:4200/api` (proxied to `:8000`) |

All bodies are JSON. Protected endpoints need `Authorization: Bearer <token>`. Errors are returned as `{"error": "<message>", "details": {...}}` with an appropriate status (400, 401, 404, 405, 409, 422, 429, 502).

## Authentication

| Method | Path | Body | Success |
|---|---|---|---|
| POST | `/api/auth/register` | `{"name", "email", "password"}` (password ≥ 8 chars) | `201 {"user", "token", "expires_at"}` · `409` if the email exists |
| POST | `/api/auth/login` | `{"email", "password"}` | `200 {"user", "token", "expires_at"}` · `401` wrong credentials · `429` after 5 failures per email+IP or 20 per IP in 15 min |
| GET | `/api/auth/me` | — | `200 {"user"}` |
| POST | `/api/auth/logout` | — | `204` (token revoked) |

Tokens are random, stored only as SHA-256 digests, and expire after `TOKEN_TTL_HOURS` (default 12).

## Health

`GET /api/health` (public) returns the API version, PHP version, database and catalog status, and the ML service status including `model_loaded`.

## Dataset catalog (public)

| Method | Path | Query | Response |
|---|---|---|---|
| GET | `/api/transactions` | `page` (1…), `per_page` (1–100, default 20), `label` (`all`\|`fraud`\|`authentic`), `q` (transaction-ID prefix) | `{"data": [summary…], "meta": {"page", "per_page", "total", "pages"}}` |
| GET | `/api/transactions/{id}` | — | `{"data": {…, "features": {68 features}}}` (the label is never inside `features`) |

## Predictions (authenticated, per analyst)

| Method | Path | Body / query | Response |
|---|---|---|---|
| POST | `/api/predictions` | `{"features": {…}}` **or** `{"transaction_ref": <catalog id>}` | `201 {"data": record}`. `422` on invalid features, `502` if the ML service is unavailable |
| GET | `/api/predictions` | `page`, `per_page` (1–100, default 10), `prediction` (`all`\|`fraud`\|`authentic`), `decision` (`all`\|`pending`\|`decided`) | `{"data": [record…], "meta": {"page", "per_page", "total", "pages"}}` |
| GET | `/api/predictions/{id}` | — | `{"data": record}` including `input` and full `result` |
| PATCH | `/api/predictions/{id}/decision` | `{"decision": "APPROVED"\|"BLOCKED"\|"ESCALATED", "note": "…"}` | `{"data": record}` |
| GET | `/api/stats` | — | `{"catalog": {...}, "predictions": {"total", "fraud_predicted", "decided"}}` |

`features` may contain any subset of the 68 model features; the ML service fills the rest with training medians. Fields named `is_fraud`, `fraud`, `target` or `label` are removed before inference.

A prediction `result` contains `prediction` (`FRAUD`/`AUTHENTIC`), `fraud_probability`, `risk_level` (`LOW`/`MEDIUM`/`HIGH`/`CRITICAL`), the ranked Saabas `explanation` and the prevention `recommendations`.

## ML service (internal)

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | `{"status", "model_loaded", "model_type", "features_count"}` |
| POST | `/predict` | Body: feature object. Called by the PHP API only. |

## Example

```bash
TOKEN=$(curl -s -X POST http://localhost:8080/api/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"Analyst","email":"analyst@example.com","password":"password123"}' | python -c "import sys,json;print(json.load(sys.stdin)['token'])")

curl -s -X POST http://localhost:8080/api/predictions \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"features":{"transaction_amt":799.99,"product_cd":"C","card4":"visa","device_type":"mobile"}}'

curl -s "http://localhost:8080/api/predictions?page=1&per_page=10&prediction=fraud" -H "Authorization: Bearer $TOKEN"
```
