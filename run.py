
import re

from yal_agent.backend_agent import handle_backend_guest_request

print("YAL Hospitality Assistant Started!")
print("Using the integrated hotel backend.\n")

guest_id = input("Enter Guest ID (demo: GUEST101): ").strip()

if not guest_id:
    print("Guest ID is required.")
    raise SystemExit(1)

while True:
    message = input("\nGuest message: ").strip()

    if message.lower() in ["exit", "quit"]:
        print("Hotel Assistant: Goodbye!")
        break

    if not message:
        continue

    # Extract room number from the guest message
    match = re.search(
        r"\broom\s*(?:no\.?\s*)?(\d+)\b",
        message,
        re.IGNORECASE
    )

    room_number = int(match.group(1)) if match else None

    # Send request through the integrated backend agent
    result = handle_backend_guest_request(
        guest_message=message,
        guest_id=guest_id,
        room_number=room_number
    )

    print("\nHotel Assistant:")
    print(result["response"])

    if result.get("action_taken"):
        print(f"Ticket ID: {result.get('ticket_id')}")
        print("Status: Request successfully created.")

    print()
