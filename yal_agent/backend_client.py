import os
from uuid import uuid4

import httpx


# -----------------------------
# Backend Configuration
# -----------------------------

BASE_URL = os.getenv(
    "HOTEL_BACKEND_URL",
    "http://127.0.0.1:8000"
)

TIMEOUT = 60.0


# -----------------------------
# Common HTTP Request Handler
# -----------------------------

def _send_request(method: str, endpoint: str, **kwargs) -> dict:
    """Send an HTTP request to the hotel backend safely."""

    try:
        response = httpx.request(
            method=method,
            url=f"{BASE_URL}{endpoint}",
            timeout=TIMEOUT,
            **kwargs
        )

        response.raise_for_status()
        return response.json()

    except httpx.HTTPStatusError as error:
        status_code = error.response.status_code

        try:
            response_data = error.response.json()
            detail = response_data.get(
                "detail",
                "Backend request failed."
            )
        except (ValueError, AttributeError):
            detail = "Backend request failed."

        return {
            "success": False,
            "error": "HTTP_ERROR",
            "status_code": status_code,
            "message": detail
        }

    except httpx.TimeoutException:
        return {
            "success": False,
            "error": "TIMEOUT",
            "message": "The hotel backend did not respond in time."
        }

    except httpx.RequestError:
        return {
            "success": False,
            "error": "CONNECTION_ERROR",
            "message": "Unable to connect to the hotel backend."
        }

    except ValueError:
        return {
            "success": False,
            "error": "INVALID_RESPONSE",
            "message": "The backend returned an invalid response."
        }

# -----------------------------
# Guest Chat
# -----------------------------

def send_guest_chat(
    guest_id: str,
    guest_message: str,
    room_number: int | None = None
) -> dict:
    """Send a guest message through the FastAPI chat endpoint."""

    payload = {
        "guest_id": guest_id,
        "guest_message": guest_message
    }

    if room_number is not None:
        payload["room_number"] = room_number

    return _send_request(
        "POST",
        "/chat",
        json=payload
    )

# -----------------------------
# Guest Lookup
# -----------------------------

def get_guest_profile(guest_id: str) -> dict:

    return _send_request(
        "GET",
        f"/guests/{guest_id}"
    )


# -----------------------------
# Reservation Lookup
# -----------------------------

def get_reservation(reservation_id: str) -> dict:

    return _send_request(
        "GET",
        f"/reservations/{reservation_id}"
    )


# -----------------------------
# Housekeeping Request
# -----------------------------

def create_housekeeping_ticket(
    guest_id: str,
    room_number: int,
    request: str,
    idempotency_key: str | None = None
) -> dict:

    if idempotency_key is None:
        idempotency_key = uuid4().hex

    return _send_request(
        "POST",
        "/housekeeping",
        json={
            "guest_id": guest_id,
            "room_number": room_number,
            "request": request
        },
        headers={
            "Idempotency-Key": idempotency_key
        }
    )


# -----------------------------
# Maintenance Request
# -----------------------------

def create_maintenance_ticket(
    guest_id: str,
    room_number: int,
    issue: str,
    idempotency_key: str | None = None
) -> dict:

    if idempotency_key is None:
        idempotency_key = uuid4().hex

    return _send_request(
        "POST",
        "/maintenance",
        json={
            "guest_id": guest_id,
            "room_number": room_number,
            "issue": issue
        },
        headers={
            "Idempotency-Key": idempotency_key
        }
    )


# -----------------------------
# Service Status
# -----------------------------

def get_ticket_status(
    guest_id: str,
    ticket_id: str
) -> dict:

    return _send_request(
        "GET",
        f"/services/{ticket_id}",
        params={
            "guest_id": guest_id
        }
    )


# -----------------------------
# Service Escalation
# -----------------------------

def escalate_service_request(
    guest_id: str,
    ticket_id: str,
    reason: str
) -> dict:

    return _send_request(
        "POST",
        f"/services/{ticket_id}/escalate",
        json={
            "guest_id": guest_id,
            "reason": reason
        }
    )


# -----------------------------
# Service Cancellation
# -----------------------------

def cancel_service_request(
    guest_id: str,
    ticket_id: str
) -> dict:

    return _send_request(
        "PATCH",
        f"/services/{ticket_id}/cancel",
        json={
            "guest_id": guest_id
        }
    )
