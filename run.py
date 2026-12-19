
import re

from yal_agent.backend_client import send_guest_chat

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

    # Extract room number from the guest message.
    match = re.search(
        r"\broom\s*(?:no\.?\s*)?(\d+)\b",
        message,
        re.IGNORECASE
    )

    room_number = int(match.group(1)) if match else None

    # Send request through FastAPI.
    result = send_guest_chat(
        guest_id=guest_id,
        guest_message=message,
        room_number=room_number
    )

    # Display a friendly response.
    print("\nHotel Assistant:")

    # 1. Handle security policy refusals first.
    if result.get("security_blocked"):
        print(
            result.get(
                "response",
                "This request violates hotel security policy."
            )
        )

    # 2. Handle backend errors.
    elif result.get("success") is False:
        status_code = result.get("status_code")

        if status_code == 403:
            print(
                "Sorry, you are not authorized to access "
                "information for that room."
            )

        elif status_code == 404:
            print("Sorry, we couldn't verify your guest account.")

        elif result.get("error") == "TIMEOUT":
            print(
                "Sorry, the hotel system is taking longer than "
                "expected. Please try again."
            )

        else:
            print(
                "Sorry, I couldn't process your request. "
                "Please contact the hotel reception."
            )

    # 3. Handle successful responses.
    else:
        print(
            result.get(
                "response",
                "No response returned by backend."
            )
        )

        if result.get("action_taken"):
            print(f"Ticket ID: {result.get('ticket_id')}")
            print("Status: Request successfully created.")

    print()
