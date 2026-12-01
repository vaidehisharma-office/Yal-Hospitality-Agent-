
import uuid

from pydantic import ValidationError

from .day4_data import GUESTS, RESERVATIONS, TICKETS
from .tool_schemas import (
    GetGuestProfileInput,
    GetReservationInput,
    CreateHousekeepingTicketInput,
    CreateMaintenanceTicketInput,
    GetTicketStatusInput,
    CancelServiceRequestInput,
    EscalateToFrontDeskInput,
)


def get_guest_profile(guest_id: str) -> dict:
    """Retrieve a guest profile using the guest ID."""

    try:
        data = GetGuestProfileInput(guest_id=guest_id)
    except ValidationError:
        return {
            "success": False,
            "error": "INVALID_INPUT",
            "message": "A valid guest ID is required."
        }

    guest = GUESTS.get(data.guest_id)

    if guest is None:
        return {
            "success": False,
            "error": "GUEST_NOT_FOUND",
            "message": "Guest record not found."
        }

    return {
        "success": True,
        "guest": guest
    }


def get_reservation(reservation_id: str) -> dict:
    """Retrieve a reservation using its reservation ID."""

    try:
        data = GetReservationInput(
            reservation_id=reservation_id
        )
    except ValidationError:
        return {
            "success": False,
            "error": "INVALID_INPUT",
            "message": "A valid reservation ID is required."
        }

    reservation = RESERVATIONS.get(data.reservation_id)

    if reservation is None:
        return {
            "success": False,
            "error": "RESERVATION_NOT_FOUND",
            "message": "Reservation record not found."
        }

    return {
        "success": True,
        "reservation": reservation
    }


def create_housekeeping_ticket(
    guest_id: str,
    room_number: int,
    request: str
) -> dict:
    """Create a housekeeping ticket for an authorized guest."""

    # Step 1: Validate input
    try:
        data = CreateHousekeepingTicketInput(
            guest_id=guest_id,
            room_number=room_number,
            request=request
        )
    except ValidationError:
        return {
            "success": False,
            "error": "INVALID_INPUT",
            "message": "Invalid housekeeping request details."
        }

    # Step 2: Check whether the guest exists
    guest = GUESTS.get(data.guest_id)

    if guest is None:
        return {
            "success": False,
            "error": "GUEST_NOT_FOUND",
            "message": "Guest record not found."
        }

    # Step 3: Verify that the room belongs to the guest
    if guest["room_number"] != data.room_number:
        return {
            "success": False,
            "error": "UNAUTHORIZED_ROOM",
            "message": "Guest is not authorized for this room."
        }

    # Step 4: Generate a ticket ID
    ticket_id = "HK-" + str(uuid.uuid4())[:8].upper()

    # Step 5: Store the ticket
    ticket = {
        "ticket_id": ticket_id,
        "guest_id": data.guest_id,
        "room_number": data.room_number,
        "request": data.request,
        "category": "HOUSEKEEPING",
        "status": "CREATED"
    }

    TICKETS[ticket_id] = ticket

    # Step 6: Return the result
    return {
        "success": True,
        "ticket": ticket,
        "message": "Housekeeping ticket created successfully."
    }


def create_maintenance_ticket(
    guest_id: str,
    room_number: int,
    issue: str
) -> dict:
    """Create a maintenance ticket for an authorized guest."""

    # Step 1: Validate input
    try:
        data = CreateMaintenanceTicketInput(
            guest_id=guest_id,
            room_number=room_number,
            issue=issue
        )
    except ValidationError:
        return {
            "success": False,
            "error": "INVALID_INPUT",
            "message": "Invalid maintenance request details."
        }

    # Step 2: Check whether the guest exists
    guest = GUESTS.get(data.guest_id)

    if guest is None:
        return {
            "success": False,
            "error": "GUEST_NOT_FOUND",
            "message": "Guest record not found."
        }

    # Step 3: Verify room ownership
    if guest["room_number"] != data.room_number:
        return {
            "success": False,
            "error": "UNAUTHORIZED_ROOM",
            "message": "Guest is not authorized for this room."
        }

    # Step 4: Generate ticket ID
    ticket_id = "MT-" + str(uuid.uuid4())[:8].upper()

    # Step 5: Store ticket
    ticket = {
        "ticket_id": ticket_id,
        "guest_id": data.guest_id,
        "room_number": data.room_number,
        "issue": data.issue,
        "category": "MAINTENANCE",
        "status": "CREATED"
    }

    TICKETS[ticket_id] = ticket

    # Step 6: Return result
    return {
        "success": True,
        "ticket": ticket,
        "message": "Maintenance ticket created successfully."
    }


def get_ticket_status(guest_id: str, ticket_id: str) -> dict:
    """Retrieve ticket status for the guest who owns the ticket."""

    # Step 1: Validate input
    try:
        data = GetTicketStatusInput(
            guest_id=guest_id,
            ticket_id=ticket_id
        )
    except ValidationError:
        return {
            "success": False,
            "error": "INVALID_INPUT",
            "message": "A valid guest ID and ticket ID are required."
        }

    # Step 2: Find the ticket
    ticket = TICKETS.get(data.ticket_id)

    if ticket is None:
        return {
            "success": False,
            "error": "TICKET_NOT_FOUND",
            "message": "Ticket not found."
        }

    # Step 3: Check ticket ownership
    if ticket["guest_id"] != data.guest_id:
        return {
            "success": False,
            "error": "UNAUTHORIZED",
            "message": "You are not authorized to view this ticket."
        }

    # Step 4: Return ticket status
    return {
        "success": True,
        "ticket_id": ticket["ticket_id"],
        "status": ticket["status"],
        "category": ticket["category"]
    }

def cancel_service_request(
    guest_id: str,
    ticket_id: str
) -> dict:
    """Cancel a service request owned by the guest."""

    # Step 1: Validate input
    try:
        data = CancelServiceRequestInput(
            guest_id=guest_id,
            ticket_id=ticket_id
        )
    except ValidationError:
        return {
            "success": False,
            "error": "INVALID_INPUT",
            "message": "A valid guest ID and ticket ID are required."
        }

    # Step 2: Find the ticket
    ticket = TICKETS.get(data.ticket_id)

    if ticket is None:
        return {
            "success": False,
            "error": "TICKET_NOT_FOUND",
            "message": "Ticket not found."
        }

    # Step 3: Verify ownership
    if ticket["guest_id"] != data.guest_id:
        return {
            "success": False,
            "error": "UNAUTHORIZED",
            "message": "You are not authorized to cancel this ticket."
        }

    # Step 4: Check whether cancellation is allowed
    if ticket["status"] != "CREATED":
        return {
            "success": False,
            "error": "CANCELLATION_NOT_ALLOWED",
            "message": "Only tickets with CREATED status can be cancelled."
        }

    # Step 5: Update ticket status
    ticket["status"] = "CANCELLED"

    return {
        "success": True,
        "ticket_id": ticket["ticket_id"],
        "status": ticket["status"],
        "message": "Service request cancelled successfully."
    }

def escalate_to_front_desk(
    guest_id: str,
    room_number: int,
    reason: str
) -> dict:
    """Escalate a guest issue to the front desk."""

    # Step 1: Validate input
    try:
        data = EscalateToFrontDeskInput(
            guest_id=guest_id,
            room_number=room_number,
            reason=reason
        )
    except ValidationError:
        return {
            "success": False,
            "error": "INVALID_INPUT",
            "message": "Invalid escalation details."
        }

    # Step 2: Check whether the guest exists
    guest = GUESTS.get(data.guest_id)

    if guest is None:
        return {
            "success": False,
            "error": "GUEST_NOT_FOUND",
            "message": "Guest record not found."
        }

    # Step 3: Verify room ownership
    if guest["room_number"] != data.room_number:
        return {
            "success": False,
            "error": "UNAUTHORIZED_ROOM",
            "message": "Guest is not authorized for this room."
        }

    # Step 4: Generate escalation ID
    escalation_id = "ESC-" + str(uuid.uuid4())[:8].upper()

    # Step 5: Store escalation as a ticket
    ticket = {
        "ticket_id": escalation_id,
        "guest_id": data.guest_id,
        "room_number": data.room_number,
        "reason": data.reason,
        "category": "FRONT_DESK_ESCALATION",
        "status": "ESCALATED"
    }

    TICKETS[escalation_id] = ticket

    # Step 6: Return result
    return {
        "success": True,
        "ticket": ticket,
        "message": "Issue escalated to the front desk successfully."
    }
