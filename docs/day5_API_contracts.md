# YAL Hospitality Backend — API Contracts

**Project:** YAL Hospitality Agent\
**Backend:** FastAPI\
**Database:** SQLite\
**API Version:** 0.1.0\
**Base URL:** `http://127.0.0.1:8000`

---

## 1. Overview

The YAL Hospitality Backend provides HTTP APIs for hotel guest operations. The AI agent communicates with this backend through an HTTP client.



The backend is responsible for validating requests, checking guest-room associations, managing service tickets, and persisting ticket records in SQLite.

### Seven operational tools

| Tool                       | HTTP Method | Endpoint                         |
| -------------------------- | ----------- | -------------------------------- |
| Guest Profile Lookup       | GET         | `/guests/{guest_id}`             |
| Reservation Lookup         | GET         | `/reservations/{reservation_id}` |
| Create Housekeeping Ticket | POST        | `/housekeeping`                  |
| Create Maintenance Ticket  | POST        | `/maintenance`                   |
| Get Ticket Status          | GET         | `/services/{ticket_id}`          |
| Escalate Service Request   | POST        | `/services/{ticket_id}/escalate` |
| Cancel Service Request     | PATCH       | `/services/{ticket_id}/cancel`   |

Additional endpoints:

- `GET /` — Backend home and health response.
- `GET /health` — Health check.

---

## 2. Common API Conventions

- Request and response bodies use JSON.
- HTTP methods represent the operation being performed.
- Successful operations return JSON responses.
- Errors use HTTP status codes and a `detail` field.
- Housekeeping and maintenance creation require an `Idempotency-Key` header.

### Common HTTP status codes

| Status | Meaning                                 |
| ------ | --------------------------------------- |
| 200    | Request successful                      |
| 403    | Guest is not authorized                 |
| 404    | Requested resource not found            |
| 409    | Operation conflicts with existing state |
| 422    | Request validation failed               |
| 500    | Internal server error                   |

---

## 3. Guest Profile Lookup

**Endpoint:** `GET /guests/{guest_id}`



Purpose: Retrieve a guest profile using the guest ID.

### Example request
```
GET /guests/GUEST101
```

### Successful response — 200
```
{
  "success": true,
  "guest": {
    "guest_id": "GUEST101",
    "name": "Aarav Sharma",
    "room_number": 402
  }
}
```

The returned guest fields depend on the configured guest record.

### Possible errors

- `404` — Guest not found.

---

## 4. Reservation Lookup

**Endpoint:** `GET /reservations/{reservation_id}`



Purpose: Retrieve reservation information using a reservation ID.

### Example request
```
GET /reservations/RES101
```

### Successful response — 200
```
{
  "success": true,
  "reservation": {
    "reservation_id": "RES101"
  }
}
```

The returned reservation fields depend on the configured reservation record.

### Possible errors

- `404` — Reservation not found.

---

## 5. Create Housekeeping Request

**Endpoint:** `POST /housekeeping`



Purpose: Create a housekeeping service ticket.

### Required header
```
Idempotency-Key: unique-request-key
```

### Request body
```
{
  "guest_id": "GUEST101",
  "room_number": 402,
  "request": "Please send fresh towels"
}
```

### Field validation

| Field       | Type    | Validation          |
| ----------- | ------- | ------------------- |
| guest_id    | String  | Minimum 1 character |
| room_number | Integer | Greater than 0      |
| request     | String  | 3–500 characters    |

### Successful response — 200
```
{
  "success": true,
  "duplicate": false,
  "ticket": {
    "ticket_id": "HK-616DCCAD",
    "guest_id": "GUEST101",
    "room_number": 402,
    "request": "Please send fresh towels",
    "status": "CREATED",
    "service_type": "HOUSEKEEPING"
  },
  "message": "Housekeeping request created successfully"
}
```

### Duplicate request behavior

When an identical request is submitted with the same idempotency key, the existing ticket is returned.
```
{
  "success": true,
  "message": "Duplicate request detected. Returning existing ticket.",
  "duplicate": true,
  "ticket": {}
}
```

If the same key is reused for a different guest, room, service type, or request description:

- `409` — Idempotency key conflict.

### Other possible errors

- `403` — Guest is not assigned to the requested room.
- `404` — Guest not found.
- `422` — Invalid request body or missing idempotency header.

---

## 6. Create Maintenance Request

**Endpoint:** `POST /maintenance`



Purpose: Create a maintenance ticket for a hotel room issue.

### Required header
```
Idempotency-Key: unique-request-key
```

### Request body
```
{
  "guest_id": "GUEST101",
  "room_number": 402,
  "issue": "Air conditioner is not cooling"
}
```

### Field validation

| Field       | Type    | Validation          |
| ----------- | ------- | ------------------- |
| guest_id    | String  | Minimum 1 character |
| room_number | Integer | Greater than 0      |
| issue       | String  | 3–500 characters    |

### Successful response — 200
```
{
  "success": true,
  "duplicate": false,
  "ticket": {
    "ticket_id": "MT-FD7C89DC",
    "guest_id": "GUEST101",
    "room_number": 402,
    "issue": "Air conditioner is not cooling",
    "status": "CREATED",
    "service_type": "MAINTENANCE"
  },
  "message": "Maintenance request created successfully"
}
```

### Duplicate request behavior

- Identical request and same key: returns the existing ticket.
- Different request and same key: returns `409 Conflict`.

### Other possible errors

- `403` — Guest is not assigned to the requested room.
- `404` — Guest not found.
- `422` — Invalid request body or missing idempotency header.

---

## 7. Get Service Ticket Status

**Endpoint:** `GET /services/{ticket_id}`



Purpose: Retrieve the status and details of a service ticket.

### Query parameter

| Parameter | Type   | Required |
| --------- | ------ | -------- |
| guest_id  | String | Yes      |

### Example request
```
GET /services/HK-616DCCAD?guest_id=GUEST101
```

### Successful response — 200
```
{
  "success": true,
  "ticket": {
    "ticket_id": "HK-616DCCAD",
    "guest_id": "GUEST101",
    "room_number": 402,
    "service_type": "HOUSEKEEPING",
    "status": "CREATED"
  }
}
```

### Possible errors

- `403` — Guest does not own the ticket.
- `404` — Service ticket not found.

---

## 8. Escalate Service Request

**Endpoint:** `POST /services/{ticket_id}/escalate`



Purpose: Escalate an existing service ticket to the front desk.

### Request body
```
{
  "guest_id": "GUEST101",
  "reason": "Issue requires urgent attention"
}
```

### Field validation

| Field    | Type   | Validation          |
| -------- | ------ | ------------------- |
| guest_id | String | Minimum 1 character |
| reason   | String | 3–500 characters    |

### Successful response — 200
```
{
  "success": true,
  "message": "Service request escalated to the front desk",
  "ticket": {
    "ticket_id": "MT-FD7C89DC",
    "status": "ESCALATED",
    "escalation_reason": "Issue requires urgent attention"
  }
}
```

### Possible errors

- `403` — Guest does not own the ticket.
- `404` — Service ticket not found.
- `422` — Invalid request body.

---

## 9. Cancel Service Request

**Endpoint:** `PATCH /services/{ticket_id}/cancel`



Purpose: Cancel an existing service ticket.

### Request body
```
{
  "guest_id": "GUEST101"
}
```

### Successful response — 200
```
{
  "success": true,
  "message": "Service request cancelled successfully",
  "ticket": {
    "ticket_id": "HK-616DCCAD",
    "status": "CANCELLED"
  }
}
```

### Business rule

Only tickets with `CREATED` status can be cancelled.

### Possible errors

- `403` — Guest does not own the ticket.
- `404` — Service ticket not found.
- `409` — Ticket is not in `CREATED` status.
- `422` — Invalid request body.

---

## 10. Ticket Status Values

The current backend uses these ticket status values:

| Status    | Meaning                         |
| --------- | ------------------------------- |
| CREATED   | Service request created         |
| ESCALATED | Request escalated to front desk |
| CANCELLED | Request cancelled               |

---

## 11. Idempotency and Duplicate Protection

Idempotency prevents duplicate service tickets when the same operation is submitted more than once.



The housekeeping and maintenance APIs require an `Idempotency-Key` header.

### Expected behavior

| Scenario                        | Expected result        |
| ------------------------------- | ---------------------- |
| First request with a new key    | Create a ticket        |
| Same request with same key      | Return existing ticket |
| Different request with same key | Return HTTP 409        |
| New request with a new key      | Create a new ticket    |

The HTTP client generates a UUID key when one is not supplied. A caller must retain and reuse the same key when retrying the same operation.

---

## 12. Authorization and Validation

The backend checks:

1. Whether the guest exists.
2. Whether the guest is assigned to the requested room.
3. Whether the guest owns the ticket being accessed.
4. Whether the ticket is eligible for cancellation.

**Current implementation limitation:** Guest identity is supplied through the `guest_id` request field or query parameter. The current mock backend does not implement real authentication or token-based identity verification. This must be added before production deployment.

---

## 13. Architecture and Data Flow
```
Guest Message
     |
     v
AI Agent
     |
     v
Intent Classification
     |
     v
Backend Tool Executor
     |
     v
HTTP Client
     |
     v
FastAPI Backend
     |
     v
Business Rule Validation
     |
     v
SQLite Database
     |
     v
API Response
     |
     v
AI Agent Response to Guest
```

---

## 14. Local Development

### Start the backend
```
python -m uvicorn backend.main:app --reload
```

### Open API documentation
```
http://127.0.0.1:8000/docs
```

### Check backend health
```
curl http://127.0.0.1:8000/health
```

### Run automated tests
```
PYTHONPATH=. pytest -v
```

---

## 15. Testing Summary

The current verified test results are:

| Test suite                      | Passed |
| ------------------------------- | ------ |
| Existing Day 1–4 tests          | 59     |
| Day 5 backend integration tests | 13     |
| Total                           | 72     |

A separate end-to-end housekeeping workflow was also verified: the agent created a ticket through FastAPI, and a subsequent API request retrieved the persisted SQLite record.



**Documentation status:** Initial API contract reference for the current mock backend implementation.