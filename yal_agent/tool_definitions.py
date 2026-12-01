from .tool_schemas import (
    GetGuestProfileInput,
    GetReservationInput,
    CreateHousekeepingTicketInput,
    CreateMaintenanceTicketInput,
    GetTicketStatusInput,
    CancelServiceRequestInput,
    EscalateToFrontDeskInput,
)


TOOL_DEFINITIONS = [
    {
        "name": "get_guest_profile",
        "description": "Retrieve a guest's profile using their guest ID.",
        "input_schema": GetGuestProfileInput.model_json_schema(),
    },
    {
        "name": "get_reservation",
        "description": "Retrieve reservation details using a reservation ID.",
        "input_schema": GetReservationInput.model_json_schema(),
    },
    {
        "name": "create_housekeeping_ticket",
        "description": "Create a housekeeping service ticket for a guest.",
        "input_schema": CreateHousekeepingTicketInput.model_json_schema(),
    },
    {
        "name": "create_maintenance_ticket",
        "description": "Create a maintenance ticket for a guest's room issue.",
        "input_schema": CreateMaintenanceTicketInput.model_json_schema(),
    },
    {
        "name": "get_ticket_status",
        "description": "Check the status of a service ticket belonging to a guest.",
        "input_schema": GetTicketStatusInput.model_json_schema(),
    },
    {
        "name": "cancel_service_request",
        "description": "Cancel a service ticket if the guest is authorized and cancellation is allowed.",
        "input_schema": CancelServiceRequestInput.model_json_schema(),
    },
    {
        "name": "escalate_to_front_desk",
        "description": "Escalate a guest's issue to the front desk.",
        "input_schema": EscalateToFrontDeskInput.model_json_schema(),
    },
]
