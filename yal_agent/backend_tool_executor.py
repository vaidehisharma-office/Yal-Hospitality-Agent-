
from .schemas import Intent

from .backend_tools import (
    get_guest_profile,
    get_reservation,
    create_housekeeping_ticket,
    create_maintenance_ticket,
    get_ticket_status,
    cancel_service_request,
    escalate_service_request,
)


# Permission table: which backend tools each intent can use
INTENT_ALLOWED_TOOLS = {
    Intent.HOUSEKEEPING: {
        "get_guest_profile",
        "create_housekeeping_ticket",
        "get_ticket_status",
        "cancel_service_request",
    },

    Intent.MAINTENANCE: {
        "get_guest_profile",
        "create_maintenance_ticket",
        "get_ticket_status",
        "cancel_service_request",
    },

    Intent.BOOKING: {
        "get_guest_profile",
        "get_reservation",
    },

    Intent.COMPLAINT: {
        "get_guest_profile",
        "get_ticket_status",
        "escalate_service_request",
    },

    Intent.EMERGENCY: {
        "get_guest_profile",
        "escalate_service_request",
    },

    Intent.FOOD: set(),
    Intent.INFORMATION: set(),
    Intent.UNKNOWN: set(),
}


# Registry of HTTP-connected backend tools
TOOL_FUNCTIONS = {
    "get_guest_profile": get_guest_profile,
    "get_reservation": get_reservation,
    "create_housekeeping_ticket": create_housekeeping_ticket,
    "create_maintenance_ticket": create_maintenance_ticket,
    "get_ticket_status": get_ticket_status,
    "cancel_service_request": cancel_service_request,
    "escalate_service_request": escalate_service_request,
}


def execute_backend_tool(
    intent: Intent,
    tool_name: str,
    arguments: dict,
) -> dict:
    """Execute an authorized tool through the hotel HTTP backend."""

    # Step 1: Check whether the tool exists
    tool_function = TOOL_FUNCTIONS.get(tool_name)

    if tool_function is None:
        return {
            "success": False,
            "error": "UNKNOWN_TOOL",
            "message": f"Tool '{tool_name}' is not registered.",
        }

    # Step 2: Check intent permissions
    allowed_tools = INTENT_ALLOWED_TOOLS.get(intent, set())

    if tool_name not in allowed_tools:
        return {
            "success": False,
            "error": "TOOL_NOT_ALLOWED",
            "message": (
                f"Intent '{intent.value}' is not allowed "
                f"to use '{tool_name}'."
            ),
        }

    # Step 3: Validate argument structure
    if not isinstance(arguments, dict):
        return {
            "success": False,
            "error": "INVALID_ARGUMENTS",
            "message": "Tool arguments must be a dictionary.",
        }

    # Step 4: Execute the backend tool
    try:
        return tool_function(**arguments)

    except TypeError:
        return {
            "success": False,
            "error": "INVALID_ARGUMENTS",
            "message": "Missing or incorrect tool arguments.",
        }
