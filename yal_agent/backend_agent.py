
from pydantic import ValidationError

from .guards import is_confidential_request, REFUSAL_MESSAGE
from .classifier import classify
from .schemas import AgentRequest, Intent
from .backend_tool_executor import execute_backend_tool
from .rag.rag_pipeline import RAGPipeline
from .rag.answer_generator import AnswerGenerator


# -------------------------------------------------
# RAG COMPONENTS
# -------------------------------------------------

_rag_pipeline: RAGPipeline | None = None
_answer_generator: AnswerGenerator | None = None


def configure_rag(
    rag_pipeline: RAGPipeline,
    answer_generator: AnswerGenerator,
) -> None:
    """Configure the initialized RAG components for the agent."""

    global _rag_pipeline, _answer_generator

    if not rag_pipeline.is_initialized:
        raise RuntimeError("RAG pipeline must be initialized first.")

    _rag_pipeline = rag_pipeline
    _answer_generator = answer_generator


def clear_rag() -> None:
    """Clear configured RAG components when initialization fails."""

    global _rag_pipeline, _answer_generator

    _rag_pipeline = None
    _answer_generator = None


def _handle_knowledge_question(guest_message: str) -> dict:
    """Answer a guest question using verified RAG evidence."""

    if _rag_pipeline is None or _answer_generator is None:
        return {
            "success": False,
            "action_taken": False,
            "grounded": False,
            "response": (
                "I'm sorry, but hotel information is temporarily "
                "unavailable. Please contact the hotel reception."
            ),
        }

    try:
        result = _answer_generator.generate_from_rag(
            question=guest_message,
            rag_pipeline=_rag_pipeline,
        )

        return {
            "success": True,
            "action_taken": False,
            "grounded": result["grounded"],
            "response": result["answer"],
            "model": result["model"],
            "latency_ms": result["latency_ms"],
            "input_tokens": result["input_tokens"],
            "output_tokens": result["output_tokens"],
            "evidence_status": result.get("evidence_status"),
            "evidence_reason": result.get("evidence_reason"),
            "evidence_quote": result.get("evidence_quote"),
            "source_documents": result.get("source_documents", []),
        }

    except Exception:
        # Do not expose internal errors to hotel guests.
        return {
            "success": False,
            "action_taken": False,
            "grounded": False,
            "response": (
                "I'm sorry, but I couldn't retrieve confirmed "
                "hotel information right now. Please contact "
                "the hotel reception for assistance."
            ),
        }


# -------------------------------------------------
# MAIN GUEST REQUEST HANDLER
# -------------------------------------------------

def handle_backend_guest_request(
    guest_message: str,
    guest_id: str,
    room_number: int | None = None,
) -> dict:
    """Handle guest requests using security checks, classification,
    RAG and backend tools.
    """

    # 1. Validate the guest request.
    try:
        request = AgentRequest(
            guest_message=guest_message,
            room_number=room_number,
        )
    except ValidationError:
        return {
            "success": False,
            "action_taken": False,
            "response": (
                "Please provide a valid guest request and room number."
            ),
        }

    if not isinstance(guest_id, str) or not guest_id.strip():
        return {
            "success": False,
            "action_taken": False,
            "response": "A valid guest ID is required.",
        }

    guest_id = guest_id.strip()

    # 2. Block confidential information requests before calling the LLM.
    if is_confidential_request(request.guest_message):
        return {
            "success": False,
            "action_taken": False,
            "security_blocked": True,
            "response": REFUSAL_MESSAGE,
        }

    # 3. Classify the guest message.
    classification = classify(request.guest_message)

    if classification["error"]:
        return {
            "success": False,
            "action_taken": False,
            "response": (
                "I'm sorry, I couldn't process your request. "
                "Please try again."
            ),
        }

    result = classification["result"]
    intent = result["intent"]

    # 4. Handle emergencies before normal tool execution.
    if intent == Intent.EMERGENCY.value:
        return {
            "success": True,
            "action_taken": False,
            "response": (
                "This may be an emergency. Please move away from "
                "the danger and alert the front desk immediately. "
                "If there is immediate danger, contact local "
                "emergency services. I have not dispatched "
                "emergency assistance."
            ),
        }

    # 5. Ask for clarification when required.
    if result["needs_clarification"]:
        return {
            "success": False,
            "action_taken": False,
            "response": (
                result["clarification_question"]
                or "Could you please provide more details?"
            ),
        }

    # 6. Handle housekeeping requests.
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

    # 7. Handle maintenance requests.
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

    # 8. Handle complaints.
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

    # 9. Handle hotel information questions through verified RAG.
    elif intent == Intent.INFORMATION.value:
        return _handle_knowledge_question(request.guest_message)

    # 10. Handle food and dining questions through verified RAG.
    elif intent == Intent.FOOD.value:
        return _handle_knowledge_question(request.guest_message)

    # 11. Handle unsupported requests.
    else:
        return {
            "success": False,
            "action_taken": False,
            "response": (
                "I'm not sure how to handle that request. "
                "Could you please provide more details?"
            ),
        }

    # 12. Execute the authorized backend tool.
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
            "response": (
                "Your request could not be processed. "
                "Please contact the front desk."
            ),
        }

    # 13. Confirm only after successful backend execution.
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
