# Day 4 — Tool Contracts and Validation

## 1. Objective

The objective of Day 4 is to develop reliable tool contracts, parameter validation, and permission-aware execution for the YAL Hospitality Agent.

The system contains seven tools that handle guest information, reservations, housekeeping, maintenance, ticket tracking, cancellation, and front-desk escalation.

All tool arguments are validated using Pydantic schemas before execution. A central tool executor checks whether a tool exists and whether the detected intent is allowed to use it.

---

## 2. Tool Contracts

### Tool 1: get_guest_profile

**Purpose:** Retrieve a guest's profile.

**Input:**
- guest_id (string, required)

**Validation:**
- Must not be empty.
- Maximum length: 50 characters.

**Output:**
- Success: Guest profile.
- Failure: Error message and error code.

**Permissions:**
- Guest identity should be authenticated before profile information is disclosed.
- The current implementation uses a guest ID lookup for demonstration.
- This tool is registered but is not currently allowed for any intent in the execution permission table.

**Failure modes:**
- INVALID_INPUT
- GUEST_NOT_FOUND

### Tool 2: get_reservation

**Purpose:** Retrieve reservation information.

**Input:**
- reservation_id (string, required)

**Validation:**
- Must not be empty.
- Maximum length: 50 characters.

**Output:**
- Success: Reservation details.
- Failure: Error message and error code.

**Permissions:**
- Currently available to the BOOKING intent through the execution permission table.
- Reservation ownership verification must be added before production use.

**Failure modes:**
- INVALID_INPUT
- RESERVATION_NOT_FOUND

### Tool 3: create_housekeeping_ticket

**Purpose:** Create a housekeeping request for a guest.

**Input:**
- guest_id (string, required)
- room_number (integer, required)
- request (string, required)

**Validation:**
- Guest ID must not be empty.
- Room number must be greater than zero.
- Request length must be between 3 and 500 characters.

**Output:**
- Success: Newly created housekeeping ticket.
- Failure: Error message and error code.

**Permissions:**
- Guest must exist.
- Requested room must match the guest's registered room.
- Available to HOUSEKEEPING intent.

**Failure modes:**
- INVALID_INPUT
- GUEST_NOT_FOUND
- UNAUTHORIZED_ROOM

### Tool 4: create_maintenance_ticket

**Purpose:** Create a maintenance request for a guest.

**Input:**
- guest_id (string, required)
- room_number (integer, required)
- issue (string, required)

**Validation:**
- Guest ID must not be empty.
- Room number must be greater than zero.
- Issue length must be between 3 and 500 characters.

**Output:**
- Success: Newly created maintenance ticket.
- Failure: Error message and error code.

**Permissions:**
- Guest must exist.
- Room number must match the guest's registered room.
- Available to MAINTENANCE intent.

**Failure modes:**
- INVALID_INPUT
- GUEST_NOT_FOUND
- UNAUTHORIZED_ROOM

### Tool 5: get_ticket_status

**Purpose:** Retrieve the status of a service ticket.

**Input:**
- guest_id (string, required)
- ticket_id (string, required)

**Validation:**
- Both fields must not be empty.
- Maximum length: 50 characters for each field.

**Output:**
- Success: Ticket ID, status, and category.
- Failure: Error message and error code.

**Permissions:**
- Guest can only access their own ticket.
- Available to HOUSEKEEPING, MAINTENANCE, and COMPLAINT intents.

**Failure modes:**
- INVALID_INPUT
- TICKET_NOT_FOUND
- UNAUTHORIZED

### Tool 6: cancel_service_request

**Purpose:** Cancel an existing service request.

**Input:**
- guest_id (string, required)
- ticket_id (string, required)

**Validation:**
- Both fields must not be empty.
- Maximum length: 50 characters for each field.

**Output:**
- Success: Confirmation of cancellation.
- Failure: Error message and error code.

**Permissions:**
- Guest can only cancel their own ticket.
- Only tickets with CREATED status can be cancelled.
- Available to HOUSEKEEPING and MAINTENANCE intents.

**Failure modes:**
- INVALID_INPUT
- TICKET_NOT_FOUND
- UNAUTHORIZED
- CANCELLATION_NOT_ALLOWED

### Tool 7: escalate_to_front_desk

**Purpose:** Escalate a guest issue to the front desk.

**Input:**
- guest_id (string, required)
- room_number (integer, required)
- reason (string, required)

**Validation:**
- Guest ID must not be empty.
- Room number must be greater than zero.
- Reason length must be between 3 and 500 characters.

**Output:**
- Success: Newly created front-desk escalation ticket.
- Failure: Error message and error code.

**Permissions:**
- Guest must exist.
- Room number must match the guest's registered room.
- Available to COMPLAINT and EMERGENCY intents.

**Failure modes:**
- INVALID_INPUT
- GUEST_NOT_FOUND
- UNAUTHORIZED_ROOM

---

## 3. Intent → Allowed Tools

The permission mapping is implemented in:

`yal_agent/tool_executor.py`

| Intent | Allowed tools |
|---|---|
| HOUSEKEEPING | create_housekeeping_ticket, get_ticket_status, cancel_service_request |
| MAINTENANCE | create_maintenance_ticket, get_ticket_status, cancel_service_request |
| BOOKING | get_reservation |
| COMPLAINT | escalate_to_front_desk, get_ticket_status |
| EMERGENCY | escalate_to_front_desk |
| FOOD | None |
| INFORMATION | None |
| UNKNOWN | None |

The execution layer checks the detected intent against this mapping before allowing a tool to execute.

A tool that is not permitted for the detected intent returns a `TOOL_NOT_ALLOWED` error.

Note: `get_guest_profile` is registered but is not currently assigned to any intent.

---

## 4. Argument Validation

Pydantic schemas are defined in:

`yal_agent/tool_schemas.py`

Each tool has a corresponding input schema.

Validation rules include:

- Guest ID cannot be empty.
- Room number must be greater than zero.
- Ticket ID cannot be empty.
- Request descriptions must have valid lengths.
- Required fields cannot be omitted.
- String inputs are stripped of leading and trailing whitespace.

The central execution layer is defined in:

`yal_agent/tool_executor.py`

The execution process follows these steps:

1. Check whether the requested tool exists in the tool registry.
2. Check whether the detected intent is allowed to use the tool.
3. Check whether arguments are provided as a dictionary.
4. Call the selected tool.
5. Validate the arguments inside the tool using its Pydantic schema.
6. Execute the operation only after validation and authorization checks pass.

Invalid arguments return structured error responses rather than proceeding with the operation.

The tool definitions exposed to the model are generated in:

`yal_agent/tool_definitions.py`

These definitions contain tool names, descriptions, and JSON schemas generated from the Pydantic models.

---

## 5. Authorization and Security

The tools include basic authorization checks:

1. Guest must exist before creating a service request.
2. Room number must match the registered guest room.
3. Guests cannot access another guest's tickets.
4. Guests cannot cancel another guest's tickets.
5. Tickets can only be cancelled when their status is CREATED.
6. Tools must be permitted for the detected intent before execution.

**Important production considerations:**

- The current project uses fictional, in-memory guest and reservation data.
- Guest IDs are supplied as tool arguments in this demonstration. A production system must derive guest identity from an authenticated session or verified token.
- Reservation ownership verification must be implemented before exposing reservation information.
- Guest profile access must be protected before disclosing personal information such as phone numbers.
- The current permission table is enforced by the local tool executor.
- The current implementation is a demonstration and is not yet connected to automatic LLM-driven function calling.

---

## 6. Failure Handling

The tools use structured error responses.

| Error code | Meaning |
|---|---|
| INVALID_INPUT | Input arguments failed validation |
| UNKNOWN_TOOL | Requested tool is not registered |
| TOOL_NOT_ALLOWED | Detected intent is not permitted to use the tool |
| INVALID_ARGUMENTS | Arguments are missing, malformed, or not provided as a dictionary |
| GUEST_NOT_FOUND | Guest record does not exist |
| RESERVATION_NOT_FOUND | Reservation does not exist |
| TICKET_NOT_FOUND | Ticket does not exist |
| UNAUTHORIZED | Guest is not permitted to access the ticket |
| UNAUTHORIZED_ROOM | Room does not belong to the guest |
| CANCELLATION_NOT_ALLOWED | Ticket cannot be cancelled in its current state |

The current implementation uses in-memory storage and does not yet implement production database persistence, network timeouts, or automatic retry handling.

---

## 7. Testing

Day 4 tests are located in:

`tests/test_day4_tools.py`

The test suite checks:

- Valid guest and reservation lookups.
- Invalid and missing records.
- Housekeeping and maintenance ticket creation.
- Invalid room numbers.
- Unauthorized room access.
- Ticket status access and ownership.
- Successful and unauthorized cancellation.
- Repeated cancellation attempts.
- Front-desk escalation.
- Unknown tool handling.
- Missing and malformed arguments.
- Intent-based tool permission enforcement.

**Latest verified test results:**

- Day 4 tests: 35 passed.
- Full project regression tests: 59 passed.

The tests verify that invalid arguments and unauthorized tool requests are rejected before the requested operation is performed.

---

## 8. Day 4 Deliverables

- Seven tool implementations.
- Typed Pydantic input schemas.
- JSON tool definitions generated from Pydantic schemas.
- Argument validation before execution.
- Basic authorization checks.
- Central tool registry.
- Intent-to-allowed-tools mapping.
- Permission-aware tool execution.
- Unit tests for tool behavior and validation.
- Tool contract documentation.

**Day 4 objective:** Establish reliable tool contracts and ensure that tool arguments are validated and tool permissions are checked before execution.

**Remaining integration work:** Connect the generated tool definitions to the LLM function-calling workflow once the model server supports the required tool-calling configuration.
