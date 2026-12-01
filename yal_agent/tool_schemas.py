
from pydantic import BaseModel, Field, ConfigDict


# Common validation rules for all tool inputs
class ToolInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


# 1. Get guest profile
class GetGuestProfileInput(ToolInput):
    guest_id: str = Field(
        min_length=1,
        max_length=50,
        description="Unique ID of the guest whose profile is requested."
    )


# 2. Get reservation
class GetReservationInput(ToolInput):
    reservation_id: str = Field(
        min_length=1,
        max_length=50,
        description="Unique ID of the reservation to retrieve."
    )


# 3. Create housekeeping ticket
class CreateHousekeepingTicketInput(ToolInput):
    guest_id: str = Field(
        min_length=1,
        max_length=50,
        description="Unique ID of the guest requesting housekeeping."
    )
    room_number: int = Field(
        gt=0,
        description="Room number assigned to the guest."
    )
    request: str = Field(
        min_length=3,
        max_length=500,
        description="Description of the housekeeping service requested."
    )


# 4. Create maintenance ticket
class CreateMaintenanceTicketInput(ToolInput):
    guest_id: str = Field(
        min_length=1,
        max_length=50,
        description="Unique ID of the guest reporting a maintenance issue."
    )
    room_number: int = Field(
        gt=0,
        description="Room number where the maintenance issue occurred."
    )
    issue: str = Field(
        min_length=3,
        max_length=500,
        description="Description of the maintenance problem."
    )


# 5. Get ticket status
class GetTicketStatusInput(ToolInput):
    guest_id: str = Field(
        min_length=1,
        max_length=50,
        description="Unique ID of the guest requesting ticket information."
    )
    ticket_id: str = Field(
        min_length=1,
        max_length=50,
        description="Unique ID of the service ticket to check."
    )


# 6. Cancel service request
class CancelServiceRequestInput(ToolInput):
    guest_id: str = Field(
        min_length=1,
        max_length=50,
        description="Unique ID of the guest requesting cancellation."
    )
    ticket_id: str = Field(
        min_length=1,
        max_length=50,
        description="Unique ID of the service ticket to cancel."
    )


# 7. Escalate to front desk
class EscalateToFrontDeskInput(ToolInput):
    guest_id: str = Field(
        min_length=1,
        max_length=50,
        description="Unique ID of the guest requesting front-desk assistance."
    )
    room_number: int = Field(
        gt=0,
        description="Room number assigned to the guest."
    )
    reason: str = Field(
        min_length=3,
        max_length=500,
        description="Reason the issue needs front-desk attention."
    )

