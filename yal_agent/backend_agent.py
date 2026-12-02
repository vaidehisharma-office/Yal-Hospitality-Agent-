
from pydantic import ValidationError

from .classifier import classify
from .schemas import AgentRequest, Intent
from .backend_tool_executor import execute_backend_tool


def handle_backend_guest_request(
    guest_message: str,
    guest_id: str,
    room_number: int | None = None,
) -> dict:
    """Handle a guest request using the FastAPI hotel backend."""

    # 1. Validate the guest request
    try:
        request = AgentRequest(
            guest_message=guest_message,
            room_number=room_number,
        )
    except ValidationError:
        return {
            "success": False,
            "action_taken": False,
            "response": "Please provide a valid guest request and room number.",
        }

    if not isinstance(guest_id, str) or not guest_id.strip():
        return {
            "success": False,
            "action_taken": False,
            "response": "A valid guest ID is required.",
        }

    guest_id = guest_id.strip()

    # 2. Classify the guest message
    classification = classify(request.guest_message)

    if classification["error"]:
        return {
            "success": False,
            "action_taken": False,
            "response": "I'm sorry, I couldn't process your request. Please try again.",
        }

    result = classification["result"]
    intent = result["intent"]

    # 3. Handle emergencies before normal tool execution
    if intent == Intent.EMERGENCY.value:
        return {
            "success": True,
            "action_taken": False,
            "response": (
                "This may be an emergency. Please move away from the danger "
                "and alert the front desk immediately. If there is immediate "
                "danger, contact local emergency services. "
                "I have not dispatched emergency assistance."
            ),
        }

    # 4. Ask for clarification when required
    if result["needs_clarification"]:
        return {
            "success": False,
            "action_taken": False,
            "response": result["clarification_question"],
        }

    # 5. Handle housekeeping requests
    if intent == Intent.HOUSEKEEPING.value:

        if request.room_number is None:
            return {
                "success": False,
                "action_taken": False,
                "response": "Could you please share your room number?",
            }

        tool_name = "create_housekeeping_ticket"
        arguments = {
            "guest_id": guest_id,
            "room_number": request.room_number,
            "request": request.guest_message,
        }

    # 6. Handle maintenance requests
    elif intent == Intent.MAINTENANCE.value:

        if request.room_number is None:
            return {
                "success": False,
                "action_taken": False,
                "response": "Could you please share your room number?",
            }

        tool_name = "create_maintenance_ticket"
        arguments = {
            "guest_id": guest_id,
            "room_number": request.room_number,
            "issue": request.guest_message,
        }

    # 7. Handle complaints
    elif intent == Intent.COMPLAINT.value:

        if request.room_number is None:
            return {
                "success": False,
                "action_taken": False,
                "response": "Could you please share your room number?",
            }

        return {
            "success": False,
            "action_taken": False,
            "response": (
                "I can help escalate an existing service ticket. "
                "Please provide its ticket number."
            ),
        }

    # 8. Handle information requests
    elif intent == Intent.INFORMATION.value:
        return {
            "success": True,
            "action_taken": False,
            "response": (
                "I don't have verified hotel information available right now. "
                "Please contact the front desk for assistance."
            ),
        }

    # 9. Handle unsupported requests
    else:
        return {
            "success": False,
            "action_taken": False,
            "response": (
                "I'm not sure how to handle that request. "
                "Could you please provide more details?"
            ),
        }

    # 10. Execute the authorized backend tool
    try:
        tool_result = execute_backend_tool(
            intent=Intent(intent),
            tool_name=tool_name,
            arguments=arguments,
        )
    except (TypeError, ValueError):
        return {
            "success": False,
            "action_taken": False,
            "response": "Your request could not be processed. Please contact the front desk.",
        }

    # 11. Confirm only after successful backend execution
    if not tool_result.get("success"):
        return {
            "success": False,
            "action_taken": False,
            "error": tool_result.get("error"),
            "response": (
                "I'm sorry, your request could not be completed. "
                "Please contact the front desk."
            ),
        }

    ticket = tool_result.get("ticket", {})
    ticket_id = ticket.get("ticket_id")

    return {
        "success": True,
        "action_taken": True,
        "ticket_id": ticket_id,
        "response": (
            f"Your request has been created successfully. "
            f"Your ticket number is {ticket_id}."
        ),
    }
