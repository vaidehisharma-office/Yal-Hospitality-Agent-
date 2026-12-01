
from .schemas import Intent

from .day4_tools import (
    get_guest_profile,
    get_reservation,
    create_housekeeping_ticket,
    create_maintenance_ticket,
    get_ticket_status,
    cancel_service_request,
    escalate_to_front_desk,
)


# Permission table: which tools each intent is allowed to use
INTENT_ALLOWED_TOOLS = {
    Intent.HOUSEKEEPING: {
        "create_housekeeping_ticket",
        "get_ticket_status",
        "cancel_service_request",
    },

    Intent.MAINTENANCE: {
        "create_maintenance_ticket",
        "get_ticket_status",
        "cancel_service_request",
    },

    Intent.BOOKING: {
        "get_reservation",
    },

    Intent.COMPLAINT: {
        "escalate_to_front_desk",
        "get_ticket_status",
    },

    Intent.EMERGENCY: {
        "escalate_to_front_desk",
    },

    Intent.FOOD: set(),
    Intent.INFORMATION: set(),
    Intent.UNKNOWN: set(),
}


# Registry of available tools
TOOL_FUNCTIONS = {
    "get_guest_profile": get_guest_profile,
    "get_reservation": get_reservation,
    "create_housekeeping_ticket": create_housekeeping_ticket,
    "create_maintenance_ticket": create_maintenance_ticket,
    "get_ticket_status": get_ticket_status,
    "cancel_service_request": cancel_service_request,
    "escalate_to_front_desk": escalate_to_front_desk,
}


def execute_tool(intent: Intent, tool_name: str, arguments: dict) -> dict:
    """Find and execute a registered tool safely."""

    # Step 1: Check whether the tool exists
    tool_function = TOOL_FUNCTIONS.get(tool_name)

    if tool_function is None:
        return {
            "success": False,
            "error": "UNKNOWN_TOOL",
            "message": f"Tool '{tool_name}' is not registered."
        }

    # Step 2: Check whether this intent is allowed to use this tool
    allowed_tools = INTENT_ALLOWED_TOOLS.get(intent, set())

    if tool_name not in allowed_tools:
        return {
            "success": False,
            "error": "TOOL_NOT_ALLOWED",
            "message": f"Intent '{intent.value}' is not allowed to use '{tool_name}'."
        }

    # Step 3: Check whether arguments are valid
    if not isinstance(arguments, dict):
        return {
            "success": False,
            "error": "INVALID_ARGUMENTS",
            "message": "Tool arguments must be provided as a dictionary."
        }

    # Step 4: Execute the selected tool
    try:
        result = tool_function(**arguments)
        return result

    except TypeError:
        return {
            "success": False,
            "error": "INVALID_ARGUMENTS",
            "message": "Missing or incorrect tool arguments."
        }
