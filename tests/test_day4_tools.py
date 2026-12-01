
import unittest

from yal_agent.schemas import Intent
from yal_agent.day4_tools import (
    get_guest_profile,
    get_reservation,
    create_housekeeping_ticket,
    create_maintenance_ticket,
    get_ticket_status,
    cancel_service_request,
    escalate_to_front_desk,
)
from yal_agent.day4_data import TICKETS
from yal_agent.tool_executor import execute_tool


class TestDay4LookupTools(unittest.TestCase):

    def test_get_existing_guest(self):
        result = get_guest_profile("GUEST101")
        self.assertTrue(result["success"])
        self.assertEqual(result["guest"]["guest_id"], "GUEST101")

    def test_get_nonexistent_guest(self):
        result = get_guest_profile("GUEST999")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "GUEST_NOT_FOUND")

    def test_get_guest_with_empty_id(self):
        result = get_guest_profile("")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "INVALID_INPUT")

    def test_get_existing_reservation(self):
        result = get_reservation("RES101")
        self.assertTrue(result["success"])
        self.assertEqual(result["reservation"]["reservation_id"], "RES101")

    def test_get_nonexistent_reservation(self):
        result = get_reservation("RES999")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "RESERVATION_NOT_FOUND")

    def test_get_reservation_with_empty_id(self):
        result = get_reservation("")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "INVALID_INPUT")


class TestDay4TicketCreationTools(unittest.TestCase):

    def setUp(self):
        TICKETS.clear()

    def test_create_housekeeping_ticket(self):
        result = create_housekeeping_ticket("GUEST101", 402, "Send two towels")
        self.assertTrue(result["success"])

    def test_housekeeping_wrong_room(self):
        result = create_housekeeping_ticket("GUEST101", 403, "Send two towels")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "UNAUTHORIZED_ROOM")

    def test_housekeeping_invalid_guest(self):
        result = create_housekeeping_ticket("GUEST999", 402, "Send two towels")
        self.assertFalse(result["success"])

    def test_housekeeping_invalid_room_number(self):
        result = create_housekeeping_ticket("GUEST101", 0, "Send two towels")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "INVALID_INPUT")

    def test_create_maintenance_ticket(self):
        result = create_maintenance_ticket("GUEST101", 402, "AC is not cooling")
        self.assertTrue(result["success"])

    def test_maintenance_wrong_room(self):
        result = create_maintenance_ticket("GUEST101", 403, "AC is not cooling")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "UNAUTHORIZED_ROOM")

    def test_maintenance_invalid_guest(self):
        result = create_maintenance_ticket("GUEST999", 402, "AC is not cooling")
        self.assertFalse(result["success"])

    def test_maintenance_invalid_room_number(self):
        result = create_maintenance_ticket("GUEST101", 0, "AC is not cooling")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "INVALID_INPUT")


class TestDay4TicketStatusTool(unittest.TestCase):

    def setUp(self):
        TICKETS.clear()
        result = create_housekeeping_ticket(
            "GUEST101", 402, "Send two towels"
        )
        self.ticket_id = result["ticket"]["ticket_id"]

    def test_guest_can_check_own_ticket(self):
        result = get_ticket_status("GUEST101", self.ticket_id)
        self.assertTrue(result["success"])
        self.assertEqual(result["ticket_id"], self.ticket_id)

    def test_guest_cannot_check_another_guests_ticket(self):
        result = get_ticket_status("GUEST102", self.ticket_id)
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "UNAUTHORIZED")

    def test_nonexistent_ticket(self):
        result = get_ticket_status("GUEST101", "HK-DOESNOTEXIST")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "TICKET_NOT_FOUND")

    def test_empty_guest_id(self):
        result = get_ticket_status("", self.ticket_id)
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "INVALID_INPUT")


class TestDay4CancellationTool(unittest.TestCase):

    def setUp(self):
        TICKETS.clear()
        result = create_housekeeping_ticket(
            "GUEST101", 402, "Send two towels"
        )
        self.ticket_id = result["ticket"]["ticket_id"]

    def test_guest_can_cancel_own_ticket(self):
        result = cancel_service_request("GUEST101", self.ticket_id)
        self.assertTrue(result["success"])

    def test_guest_cannot_cancel_another_guests_ticket(self):
        result = cancel_service_request("GUEST102", self.ticket_id)
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "UNAUTHORIZED")

    def test_cancel_nonexistent_ticket(self):
        result = cancel_service_request("GUEST101", "HK-DOESNOTEXIST")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "TICKET_NOT_FOUND")

    def test_cannot_cancel_ticket_twice(self):
        first_result = cancel_service_request("GUEST101", self.ticket_id)
        self.assertTrue(first_result["success"])

        second_result = cancel_service_request("GUEST101", self.ticket_id)
        self.assertFalse(second_result["success"])
        self.assertEqual(
            second_result["error"],
            "CANCELLATION_NOT_ALLOWED"
        )

    def test_cancel_with_empty_guest_id(self):
        result = cancel_service_request("", self.ticket_id)
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "INVALID_INPUT")


class TestDay4EscalationTool(unittest.TestCase):

    def setUp(self):
        TICKETS.clear()

    def test_valid_guest_escalation(self):
        result = escalate_to_front_desk(
            "GUEST101", 402, "Guest needs urgent assistance"
        )
        self.assertTrue(result["success"])

    def test_escalation_wrong_room(self):
        result = escalate_to_front_desk(
            "GUEST101", 403, "Guest needs urgent assistance"
        )
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "UNAUTHORIZED_ROOM")

    def test_escalation_invalid_guest(self):
        result = escalate_to_front_desk(
            "GUEST999", 402, "Guest needs urgent assistance"
        )
        self.assertFalse(result["success"])

    def test_escalation_invalid_room_number(self):
        result = escalate_to_front_desk(
            "GUEST101", 0, "Guest needs urgent assistance"
        )
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "INVALID_INPUT")


class TestToolExecutor(unittest.TestCase):

    def setUp(self):
        TICKETS.clear()

    def test_execute_valid_housekeeping_tool(self):
        result = execute_tool(
            Intent.HOUSEKEEPING,
            "create_housekeeping_ticket",
            {
                "guest_id": "GUEST101",
                "room_number": 402,
                "request": "Send two towels"
            }
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["ticket"]["category"], "HOUSEKEEPING")

    def test_execute_unknown_tool(self):
        result = execute_tool(
            Intent.HOUSEKEEPING,
            "unknown_tool",
            {}
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "UNKNOWN_TOOL")

    def test_execute_missing_arguments(self):
        result = execute_tool(
            Intent.HOUSEKEEPING,
            "create_housekeeping_ticket",
            {
                "guest_id": "GUEST101",
                "request": "Send two towels"
            }
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "INVALID_ARGUMENTS")

    def test_execute_malformed_arguments(self):
        result = execute_tool(
            Intent.HOUSEKEEPING,
            "create_housekeeping_ticket",
            "not a dictionary"
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "INVALID_ARGUMENTS")

    def test_execute_unauthorized_room(self):
        result = execute_tool(
            Intent.HOUSEKEEPING,
            "create_housekeeping_ticket",
            {
                "guest_id": "GUEST101",
                "room_number": 403,
                "request": "Send two towels"
            }
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "UNAUTHORIZED_ROOM")

    def test_housekeeping_cannot_use_maintenance_tool(self):
        result = execute_tool(
            Intent.HOUSEKEEPING,
            "create_maintenance_ticket",
            {
                "guest_id": "GUEST101",
                "room_number": 402,
                "issue": "AC is not cooling"
            }
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "TOOL_NOT_ALLOWED")

    def test_maintenance_can_use_maintenance_tool(self):
        result = execute_tool(
            Intent.MAINTENANCE,
            "create_maintenance_ticket",
            {
                "guest_id": "GUEST101",
                "room_number": 402,
                "issue": "AC is not cooling"
            }
        )

        self.assertTrue(result["success"])

    def test_unknown_intent_cannot_use_tools(self):
        result = execute_tool(
            Intent.UNKNOWN,
            "create_housekeeping_ticket",
            {
                "guest_id": "GUEST101",
                "room_number": 402,
                "request": "Send two towels"
            }
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "TOOL_NOT_ALLOWED")


if __name__ == "__main__":
    unittest.main()
