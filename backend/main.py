
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field

from backend.data import (
    GUESTS,
    RESERVATIONS,
    save_ticket,
    get_ticket,
    update_ticket,
)

from yal_agent.backend_agent import (
    configure_rag,
    handle_backend_guest_request,
)
from yal_agent.rag.rag_pipeline import RAGPipeline
from yal_agent.rag.answer_generator import AnswerGenerator


# -----------------------------
# RAG Application Lifecycle
# -----------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize shared RAG components when the API starts."""

    rag_pipeline = RAGPipeline()

    try:
        initialization_result = rag_pipeline.initialize()

        answer_generator = AnswerGenerator()

        configure_rag(
            rag_pipeline=rag_pipeline,
            answer_generator=answer_generator,
        )

        app.state.rag_pipeline = rag_pipeline
        app.state.answer_generator = answer_generator

        print("RAG initialization successful:")
        print(initialization_result)

    except Exception as error:
        app.state.rag_pipeline = None
        app.state.answer_generator = None

        print(
            "WARNING: RAG initialization failed:",
            type(error).__name__,
            str(error),
        )

    yield

    app.state.rag_pipeline = None
    app.state.answer_generator = None


# -----------------------------
# Request Models
# -----------------------------

class HousekeepingRequest(BaseModel):
    guest_id: str = Field(min_length=1)
    room_number: int = Field(gt=0)
    request: str = Field(min_length=3, max_length=500)


class MaintenanceRequest(BaseModel):
    guest_id: str = Field(min_length=1)
    room_number: int = Field(gt=0)
    issue: str = Field(min_length=3, max_length=500)


class EscalationRequest(BaseModel):
    guest_id: str = Field(min_length=1)
    reason: str = Field(min_length=3, max_length=500)


class CancelServiceRequest(BaseModel):
    guest_id: str = Field(min_length=1)


class GuestChatRequest(BaseModel):
    guest_id: str = Field(min_length=1)
    guest_message: str = Field(min_length=1, max_length=2000)
    room_number: int | None = Field(default=None, gt=0)


# -----------------------------
# FastAPI Application
# -----------------------------

app = FastAPI(
    title="YAL Hospitality Backend",
    description="Backend API for the YAL Hospitality Agent",
    version="0.2.0",
    lifespan=lifespan,
)


# -----------------------------
# Shared Idempotency Check
# -----------------------------

def handle_saved_ticket(save_result, expected_ticket):
    """
    Return the existing ticket for an identical repeated request.
    Reject reuse of an idempotency key for a different request.
    """

    if save_result["conflict"]:
        raise HTTPException(
            status_code=409,
            detail=(
                "This Idempotency-Key has already been used "
                "for a different request."
            ),
        )

    if save_result["created"]:
        return {
            "success": True,
            "duplicate": False,
            "ticket": save_result["ticket"],
        }

    return {
        "success": True,
        "message": (
            "Duplicate request detected. Returning existing ticket."
        ),
        "duplicate": True,
        "ticket": save_result["ticket"],
    }


# -----------------------------
# Home and Health Endpoints
# -----------------------------

@app.get("/")
def home():
    return {
        "message": "YAL Hospitality Backend is running!",
        "status": "healthy",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "YAL Hospitality Backend",
        "rag_initialized": getattr(
            app.state,
            "rag_pipeline",
            None,
        ) is not None,
    }


# -----------------------------
# Guest Chat API
# -----------------------------

@app.post("/chat")
def guest_chat(data: GuestChatRequest):
    """Process a guest message through the unified Hospitality Agent."""

    guest = GUESTS.get(data.guest_id)

    if guest is None:
        raise HTTPException(
            status_code=404,
            detail="Guest not found",
        )

    if (
        data.room_number is not None
        and guest["room_number"] != data.room_number
    ):
        raise HTTPException(
            status_code=403,
            detail="Guest is not assigned to this room",
        )

    result = handle_backend_guest_request(
        guest_message=data.guest_message,
        guest_id=data.guest_id,
        room_number=(
            data.room_number
            if data.room_number is not None
            else guest["room_number"]
        ),
    )

    return result


# -----------------------------
# Guest Lookup API
# -----------------------------

@app.get("/guests/{guest_id}")
def get_guest(guest_id: str):

    guest = GUESTS.get(guest_id)

    if guest is None:
        raise HTTPException(
            status_code=404,
            detail="Guest not found",
        )

    return {
        "success": True,
        "guest": guest,
    }


# -----------------------------
# Reservation Lookup API
# -----------------------------

@app.get("/reservations/{reservation_id}")
def get_reservation(reservation_id: str):

    reservation = RESERVATIONS.get(reservation_id)

    if reservation is None:
        raise HTTPException(
            status_code=404,
            detail="Reservation not found",
        )

    return {
        "success": True,
        "reservation": reservation,
    }


# -----------------------------
# Housekeeping Request API
# -----------------------------

@app.post("/housekeeping")
def create_housekeeping_request(
    data: HousekeepingRequest,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=1,
        max_length=100,
    ),
):

    guest = GUESTS.get(data.guest_id)

    if guest is None:
        raise HTTPException(
            status_code=404,
            detail="Guest not found",
        )

    if guest["room_number"] != data.room_number:
        raise HTTPException(
            status_code=403,
            detail="Guest is not assigned to this room",
        )

    ticket_id = f"HK-{uuid4().hex[:8].upper()}"

    ticket = {
        "ticket_id": ticket_id,
        "guest_id": data.guest_id,
        "room_number": data.room_number,
        "request": data.request,
        "status": "CREATED",
        "service_type": "HOUSEKEEPING",
    }

    save_result = save_ticket(
        ticket,
        idempotency_key=idempotency_key,
    )

    response = handle_saved_ticket(save_result, ticket)

    if response.get("duplicate"):
        response["message"] = (
            "Duplicate request detected. Returning existing ticket."
        )
    else:
        response["message"] = (
            "Housekeeping request created successfully"
        )

    return response


# -----------------------------
# Maintenance Request API
# -----------------------------

@app.post("/maintenance")
def create_maintenance_request(
    data: MaintenanceRequest,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=1,
        max_length=100,
    ),
):

    guest = GUESTS.get(data.guest_id)

    if guest is None:
        raise HTTPException(
            status_code=404,
            detail="Guest not found",
        )

    if guest["room_number"] != data.room_number:
        raise HTTPException(
            status_code=403,
            detail="Guest is not assigned to this room",
        )

    ticket_id = f"MT-{uuid4().hex[:8].upper()}"

    ticket = {
        "ticket_id": ticket_id,
        "guest_id": data.guest_id,
        "room_number": data.room_number,
        "issue": data.issue,
        "status": "CREATED",
        "service_type": "MAINTENANCE",
    }

    save_result = save_ticket(
        ticket,
        idempotency_key=idempotency_key,
    )

    response = handle_saved_ticket(save_result, ticket)

    if response.get("duplicate"):
        response["message"] = (
            "Duplicate request detected. Returning existing ticket."
        )
    else:
        response["message"] = (
            "Maintenance request created successfully"
        )

    return response


# -----------------------------
# Service Status API
# -----------------------------

@app.get("/services/{ticket_id}")
def get_service_status(ticket_id: str, guest_id: str):

    ticket = get_ticket(ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Service ticket not found",
        )

    if ticket["guest_id"] != guest_id:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to access this ticket",
        )

    return {
        "success": True,
        "ticket": ticket,
    }


# -----------------------------
# Service Escalation API
# -----------------------------

@app.post("/services/{ticket_id}/escalate")
def escalate_service(ticket_id: str, data: EscalationRequest):

    ticket = get_ticket(ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Service ticket not found",
        )

    if ticket["guest_id"] != data.guest_id:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to escalate this ticket",
        )

    ticket["status"] = "ESCALATED"
    ticket["escalation_reason"] = data.reason

    update_ticket(ticket)

    return {
        "success": True,
        "message": "Service request escalated to the front desk",
        "ticket": ticket,
    }


# -----------------------------
# Service Cancellation API
# -----------------------------

@app.patch("/services/{ticket_id}/cancel")
def cancel_service(ticket_id: str, data: CancelServiceRequest):

    ticket = get_ticket(ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Service ticket not found",
        )

    if ticket["guest_id"] != data.guest_id:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to cancel this ticket",
        )

    if ticket["status"] != "CREATED":
        raise HTTPException(
            status_code=409,
            detail="Only tickets with CREATED status can be cancelled",
        )

    ticket["status"] = "CANCELLED"

    update_ticket(ticket)

    return {
        "success": True,
        "message": "Service request cancelled successfully",
        "ticket": ticket,
    }
