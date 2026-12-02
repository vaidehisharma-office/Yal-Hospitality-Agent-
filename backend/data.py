import sqlite3
from pathlib import Path

# Mock hotel guest data

GUESTS = {
    "GUEST101": {
        "guest_id": "GUEST101",
        "name": "Aarav Sharma",
        "room_number": 402,
        "phone": "9999990001"
    },
    "GUEST102": {
        "guest_id": "GUEST102",
        "name": "Ananya Mehta",
        "room_number": 403,
        "phone": "9999990002"
    }
}


# Mock hotel reservation data

RESERVATIONS = {
    "RES101": {
        "reservation_id": "RES101",
        "guest_id": "GUEST101",
        "room_number": 402,
        "status": "CONFIRMED",
        "check_in": "2026-12-02",
        "check_out": "2026-12-05"
    },
    "RES102": {
        "reservation_id": "RES102",
        "guest_id": "GUEST102",
        "room_number": 403,
        "status": "CONFIRMED",
        "check_in": "2026-12-02",
        "check_out": "2026-12-06"
    }
}


# SQLite database configuration

DATABASE_PATH = Path(__file__).resolve().parent / "hotel.db"


# Initialize database and safely migrate existing tickets

def initialize_database():
    with sqlite3.connect(DATABASE_PATH) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id TEXT PRIMARY KEY,
                guest_id TEXT NOT NULL,
                room_number INTEGER NOT NULL,
                service_type TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL,
                escalation_reason TEXT
            )
        """)

        columns = {
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(tickets)"
            ).fetchall()
        }

        if "idempotency_key" not in columns:
            connection.execute(
                "ALTER TABLE tickets ADD COLUMN idempotency_key TEXT"
            )

        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_tickets_idempotency_key
            ON tickets(idempotency_key)
            WHERE idempotency_key IS NOT NULL
        """)

        connection.commit()


# Convert a database row into a ticket dictionary

def _row_to_ticket(row):
    if row is None:
        return None

    ticket = dict(row)

    if ticket["service_type"] == "HOUSEKEEPING":
        ticket["request"] = ticket.pop("description")
    else:
        ticket["issue"] = ticket.pop("description")

    return ticket


# Save a ticket with optional idempotency protection


def save_ticket(ticket, idempotency_key=None):
    with sqlite3.connect(DATABASE_PATH) as connection:
        # Set row_factory BEFORE fetching rows so we can access columns by name.
        connection.row_factory = sqlite3.Row

        # Lock the transaction to prevent simultaneous duplicate inserts.
        connection.execute("BEGIN IMMEDIATE")

        description = ticket.get(
            "request",
            ticket.get("issue", ticket.get("description", ""))
        )

        if idempotency_key is not None:
            existing = connection.execute(
                """
                SELECT * FROM tickets
                WHERE idempotency_key = ?
                """,
                (idempotency_key,)
            ).fetchone()

            if existing is not None:
                existing_ticket = _row_to_ticket(existing)

                same_request = (
                    existing_ticket["guest_id"] == ticket["guest_id"]
                    and existing_ticket["room_number"] == ticket["room_number"]
                    and existing_ticket["service_type"] == ticket["service_type"]
                    and existing_ticket.get(
                        "request",
                        existing_ticket.get("issue", "")
                    ) == description
                )

                if not same_request:
                    return {
                        "created": False,
                        "conflict": True,
                        "ticket": None
                    }

                return {
                    "created": False,
                    "conflict": False,
                    "ticket": existing_ticket
                }

        connection.execute(
            """
            INSERT INTO tickets (
                ticket_id,
                guest_id,
                room_number,
                service_type,
                description,
                status,
                escalation_reason,
                idempotency_key
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ticket["ticket_id"],
                ticket["guest_id"],
                ticket["room_number"],
                ticket["service_type"],
                description,
                ticket["status"],
                ticket.get("escalation_reason"),
                idempotency_key
            )
        )

        return {
            "created": True,
            "conflict": False,
            "ticket": ticket
        }


# Retrieve a ticket

def get_ticket(ticket_id):

    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.row_factory = sqlite3.Row

        row = connection.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?",
            (ticket_id,)
        ).fetchone()

        return _row_to_ticket(row)


# Update a ticket

def update_ticket(ticket):

    description = ticket.get("request") or ticket.get("issue")

    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            """
            UPDATE tickets
            SET status = ?, escalation_reason = ?, description = ?
            WHERE ticket_id = ?
            """,
            (
                ticket["status"],
                ticket.get("escalation_reason"),
                description,
                ticket["ticket_id"]
            )
        )
        connection.commit()


# Initialize the database when this module loads

initialize_database()
