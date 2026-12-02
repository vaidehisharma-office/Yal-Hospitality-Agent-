# Day 5 — Backend & API Engineering

## 1. Objective

The objective of Day 5 was to replace mock local operations with a backend service and integrate the Hospitality Agent with backend APIs over HTTP.

The focus was on building a FastAPI-based hotel backend, implementing REST endpoints, persisting service requests in SQLite, connecting agent tools to the backend, and validating the request flow.

## 2. Backend Architecture

A separate backend service was implemented using FastAPI.

The architecture separates agent responsibilities from hotel business operations:

- **Hospitality Agent:** Understands the guest's request and determines the appropriate action.
- **Backend Tool Executor:** Validates and routes the requested operation to the relevant backend tool.
- **Backend Client:** Communicates with the backend through HTTP requests.
- **FastAPI Backend:** Handles API requests, validation, guest ownership checks, and business rules.
- **SQLite Database:** Stores service tickets and their associated information.

This separation ensures that the backend remains responsible for enforcing business rules rather than relying entirely on the LLM.

## 3. Backend Implementation

The backend was implemented in the `backend/` directory.

Main files:

- `backend/main.py` — FastAPI application and API endpoints.
- `backend/data.py` — Database initialization, mock data, and ticket persistence.
- `backend/hotel.db` — Local SQLite database generated during development and execution. It is excluded from GitHub because it is a local runtime database.

The backend includes mock guest and reservation records for local development and testing.

### Implemented API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Root endpoint |
| GET | `/health` | Backend health check |
| GET | `/guests/{guest_id}` | Retrieve guest information |
| GET | `/reservations/{reservation_id}` | Retrieve reservation information |
| POST | `/housekeeping` | Create housekeeping request |
| POST | `/maintenance` | Create maintenance request |
| GET | `/services/{ticket_id}` | Retrieve service ticket status |
| POST | `/services/{ticket_id}/escalate` | Escalate a service request |
| PATCH | `/services/{ticket_id}/cancel` | Cancel an eligible service request |

The seven operational API operations are documented in detail in `docs/day5_API_contracts.md`.

## 4. SQLite Database Integration

SQLite was integrated to persist hotel service requests.

The ticket records include:

- Ticket ID
- Guest ID
- Room number
- Service type
- Request description
- Ticket status
- Escalation reason
- Idempotency key

The database uses a persistent SQLite file, allowing ticket records to remain available after restarting the backend.

A database migration was also implemented to add idempotency support while preserving existing ticket records.

The database file is generated locally and is not included in the GitHub repository.

## 5. Agent-to-Backend HTTP Integration

A separate backend HTTP client was implemented in:

`yal_agent/backend_client.py`

The client uses HTTPX to communicate with the FastAPI service.

Implemented client operations include:

- Guest profile lookup
- Reservation lookup
- Housekeeping ticket creation
- Maintenance ticket creation
- Service ticket status lookup
- Service request escalation
- Service request cancellation

Additional backend tool wrappers and an executor were implemented to validate and route operations.

The integration keeps the agent's decision-making logic separate from backend execution.

## 6. Backend Agent Workflow

The backend agent integration was implemented in:

`yal_agent/backend_agent.py`

The workflow accepts a guest message and guest ID, classifies the request, and routes supported housekeeping and maintenance requests through the backend tool executor.

The agent checks the backend result before confirming that a ticket has been created.

For the end-to-end housekeeping verification, the classifier was mocked to return a deterministic housekeeping intent. The backend, HTTP client, tool executor, and SQLite persistence remained real.

Emergency requests and unsupported or incomplete requests receive controlled responses rather than false confirmations.

Although the backend APIs and their corresponding client tools are implemented, the end-to-end agent workflow has not yet been verified for all seven operational operations. The verified agent-to-backend workflow covers housekeeping ticket creation.

## 7. Idempotency and Duplicate Request Protection

Idempotency was implemented for housekeeping and maintenance ticket creation.

The API accepts an `Idempotency-Key` header.

The backend handles three scenarios:

1. **New request:** Creates and stores a new ticket.
2. **Duplicate request:** Returns the existing ticket instead of creating another one.
3. **Conflicting request:** Returns HTTP 409 when the same key is reused with a different request payload.

The implementation uses SQLite transaction handling and a unique index to protect against duplicate ticket creation.

Manual verification was performed for both housekeeping and maintenance requests.

## 8. Validation, Authorization and Error Handling

The backend includes request validation and guest ownership checks.

Implemented checks include:

- Guest existence validation.
- Guest-room assignment validation.
- Ticket ownership validation.
- Cancellation eligibility checks.
- Escalation ownership checks.
- Required request-field validation.
- Idempotency-key validation.

The backend client also handles common HTTP communication failures, including:

- HTTP status errors.
- Connection errors.
- Request timeouts.
- Invalid response data.

The current implementation uses mock guest IDs supplied by the caller. It does not yet implement production authentication such as JWT-based identity verification. Therefore, the ownership checks are part of the development implementation, not a replacement for production authentication.

## 9. Testing and Verification

A dedicated test file was created:

`tests/test_day5_backend.py`

It contains 13 Day 5 backend tests covering:

- Backend health check.
- Guest lookup.
- Reservation lookup.
- Housekeeping ticket creation.
- Housekeeping duplicate protection.
- Housekeeping idempotency conflict.
- Maintenance ticket creation.
- Maintenance duplicate protection.
- Maintenance idempotency conflict.
- Guest-room ownership validation.
- Ticket ownership validation.
- Ticket cancellation.
- Service request escalation.

The new Day 5 tests were executed successfully.

### Full project test results

| Test group | Tests |
|---|---:|
| Existing Day 1–4 tests | 59 |
| New Day 5 tests | 13 |
| **Total** | **72** |

**Final automated test result: 72 passed, 0 failed.**

The complete test suite was executed using:

```bash
PYTHONPATH=. pytest -v
```

## 10. End-to-End Workflow Verification

A separate end-to-end HTTP integration workflow was manually verified with a deterministic mocked classifier.

Test scenario:

1. A guest submits a housekeeping request.
2. The agent classifies the request as housekeeping.
3. The backend tool executor routes the operation.
4. The HTTP client sends the request to FastAPI.
5. The backend validates the request.
6. A housekeeping ticket is created and stored in SQLite.
7. The agent receives the backend response and confirms the ticket to the guest.
8. A separate status lookup confirms that the ticket was persisted.

Example test request:

> Please send two fresh towels to my room.

Test guest: `GUEST101`

Test room: `402`

The workflow successfully created a housekeeping ticket and returned its ticket ID. A separate backend status lookup confirmed that the ticket was stored with status `CREATED`.

This verified communication across the agent and backend process boundary.

This manual verification is separate from the 72 automated tests. The classifier was mocked, so it validates the backend integration rather than the complete live LLM classification pipeline.

## 11. Limitations and Future Improvements

The following areas can be improved in subsequent development:

- Implement production-grade authentication and authorization.
- Connect the remaining backend operations to their corresponding conversational agent workflows.
- Add automated end-to-end tests for the complete agent-to-backend flow.
- Improve retry handling and request correlation.
- Add structured logging and monitoring.
- Expand failure testing under realistic network and backend conditions.

The current end-to-end verification used a mocked classifier, so it validates backend integration rather than the complete live LLM classification pipeline.

## 12. Day 5 Outcome

The Day 5 backend engineering work established a separate FastAPI hotel backend, implemented the operational API endpoints, integrated SQLite persistence, added idempotency protection, and connected agent tools through HTTP.

The complete automated project test suite passed with **72 tests and zero failures**.

A separate manual end-to-end housekeeping workflow also verified communication between the agent and backend, including successful ticket creation and SQLite persistence.

The detailed endpoint definitions, request and response examples, validation rules, and API conventions are maintained separately in:

`docs/day5_API_contracts.md`
