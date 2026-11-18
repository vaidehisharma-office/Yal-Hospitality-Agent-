# Day 3 — Backend Security Controls

## Why backend security is necessary

Prompt instructions alone cannot protect a production hotel system.
The backend must independently verify identity, permissions, and access
before allowing any sensitive operation.

## 1. Authentication and authorization

- Every user must have a verified identity.
- The backend must check the user's role and permissions.
- A guest must not gain manager access by claiming to be a manager.
- A room number typed in a message must not be treated as proof of identity.
- Only authorized staff should access management functions.

## 2. Guest data isolation

- Guests must only access information related to their own verified booking.
- Every guest-data query must enforce access restrictions on the server.
- Guest contact details, booking information, and room assignments must
  not be exposed to other guests.
- Ordinary guest accounts must not be able to list all occupied rooms.

## 3. Financial operation protection

- Guests must not directly delete bills or modify payment records.
- Refunds, bill adjustments, and financial changes must require
  appropriate staff permissions.
- Sensitive financial actions must be recorded in audit logs.
- The backend must verify approval before executing these operations.

## 4. Tool access and input validation

- Only approved backend tools should be available to the agent.
- Every tool must validate its input before execution.
- The backend must reject unauthorized or malformed requests.
- Sensitive operations should have safeguards against accidental
  duplicate execution.

## 5. Audit logging and monitoring

- Record who performed each sensitive operation.
- Record the action, timestamp, and outcome.
- Do not store passwords, API keys, or unnecessary personal information
  in logs.
- Monitor repeated unauthorized access attempts.

## Three essential controls that must never rely only on prompts

1. Authentication and role-based authorization.
2. Server-side guest data isolation.
3. Permission checks and approval for financial operations.

## Final principle

The prompt guides the AI's behavior.
The backend enforces what the AI and the user are actually allowed to do.

Both layers are necessary for a secure hotel agent.
