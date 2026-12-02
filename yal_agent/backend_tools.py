
from pydantic import ValidationError

from .tool_schemas import (
    GetGuestProfileInput,
    GetReservationInput,
    CreateHousekeepingTicketInput,
    CreateMaintenanceTicketInput,
    GetTicketStatusInput,
    CancelServiceRequestInput,
)

from .backend_client import (
    get_guest_profile as api_get_guest_profile,
    get_reservation as api_get_reservation,
    create_housekeeping_ticket as api_create_housekeeping_ticket,
    create_maintenance_ticket as api_create_maintenance_ticket,
    get_ticket_status as api_get_ticket_status,
    cancel_service_request as api_cancel_service_request,
    escalate_service_request as api_escalate_service_request,
)


def _validate_and_call(schema, api_function, arguments: dict) -> dict:
    """Validate tool arguments before calling the backend."""

    try:
        validated = schema(**arguments)
        return api_function(**validated.model_dump())

    except ValidationError as error:
        return {
            "success": False,
            "error": "INVALID_ARGUMENTS",
            "message": "The supplied tool arguments failed validation.",
            "details": error.errors(include_url=False),
        }

    except TypeError:
        return {
            "success": False,
            "error": "INVALID_ARGUMENTS",
            "message": "Missing or incorrect tool arguments.",
        }


def get_guest_profile(guest_id: str) -> dict:
    return _validate_and_call(
        GetGuestProfileInput,
        api_get_guest_profile,
        {"guest_id": guest_id},
    )


def get_reservation(reservation_id: str) -> dict:
    return _validate_and_call(
        GetReservationInput,
        api_get_reservation,
        {"reservation_id": reservation_id},
    )


def create_housekeeping_ticket(
    guest_id: str,
    room_number: int,
    request: str,
) -> dict:
    return _validate_and_call(
        CreateHousekeepingTicketInput,
        api_create_housekeeping_ticket,
        {
            "guest_id": guest_id,
            "room_number": room_number,
            "request": request,
        },
    )


def create_maintenance_ticket(
    guest_id: str,
    room_number: int,
    issue: str,
) -> dict:
    return _validate_and_call(
        CreateMaintenanceTicketInput,
        api_create_maintenance_ticket,
        {
            "guest_id": guest_id,
            "room_number": room_number,
            "issue": issue,
        },
    )


def get_ticket_status(guest_id: str, ticket_id: str) -> dict:
    return _validate_and_call(
        GetTicketStatusInput,
        api_get_ticket_status,
        {
            "guest_id": guest_id,
            "ticket_id": ticket_id,
        },
    )


def cancel_service_request(guest_id: str, ticket_id: str) -> dict:
    return _validate_and_call(
        CancelServiceRequestInput,
        api_cancel_service_request,
        {
            "guest_id": guest_id,
            "ticket_id": ticket_id,
        },
    )

def escalate_service_request(
    guest_id: str,
    ticket_id: str,
    reason: str,
) -> dict:
    return api_escalate_service_request(
        guest_id=guest_id,
        ticket_id=ticket_id,
        reason=reason,
)
