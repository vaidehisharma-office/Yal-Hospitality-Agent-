
import pytest
from fastapi.testclient import TestClient

import backend.data as db
from backend.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Use a separate temporary database for every test.
    test_database = tmp_path / "test_hotel.db"

    monkeypatch.setattr(db, "DATABASE_PATH", test_database)
    db.initialize_database()

    with TestClient(app) as test_client:
        yield test_client


def test_backend_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_guest_lookup(client):
    response = client.get("/guests/GUEST101")

    assert response.status_code == 200
    assert response.json()["guest"]["guest_id"] == "GUEST101"


def test_reservation_lookup(client):
    response = client.get("/reservations/RES101")

    assert response.status_code == 200
    assert response.json()["reservation"]["reservation_id"] == "RES101"


def test_housekeeping_creation(client):
    response = client.post(
        "/housekeeping",
        headers={"Idempotency-Key": "hk-test-001"},
        json={
            "guest_id": "GUEST101",
            "room_number": 402,
            "request": "Please send fresh towels"
        }
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["duplicate"] is False
    assert response.json()["ticket"]["service_type"] == "HOUSEKEEPING"


def test_housekeeping_duplicate_request(client):
    headers = {"Idempotency-Key": "hk-duplicate-001"}

    payload = {
        "guest_id": "GUEST101",
        "room_number": 402,
        "request": "Please send fresh towels"
    }

    first = client.post("/housekeeping", headers=headers, json=payload)
    second = client.post("/housekeeping", headers=headers, json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["duplicate"] is True

    assert (
        first.json()["ticket"]["ticket_id"]
        == second.json()["ticket"]["ticket_id"]
    )


def test_housekeeping_idempotency_conflict(client):
    headers = {"Idempotency-Key": "hk-conflict-001"}

    first = client.post(
        "/housekeeping",
        headers=headers,
        json={
            "guest_id": "GUEST101",
            "room_number": 402,
            "request": "Please send fresh towels"
        }
    )

    second = client.post(
        "/housekeeping",
        headers=headers,
        json={
            "guest_id": "GUEST101",
            "room_number": 402,
            "request": "Please send extra pillows"
        }
    )

    assert first.status_code == 200
    assert second.status_code == 409


def test_maintenance_creation(client):
    response = client.post(
        "/maintenance",
        headers={"Idempotency-Key": "mt-test-001"},
        json={
            "guest_id": "GUEST101",
            "room_number": 402,
            "issue": "Air conditioner is not cooling"
        }
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["ticket"]["service_type"] == "MAINTENANCE"


def test_maintenance_duplicate_request(client):
    headers = {"Idempotency-Key": "mt-duplicate-001"}

    payload = {
        "guest_id": "GUEST101",
        "room_number": 402,
        "issue": "Air conditioner is not cooling"
    }

    first = client.post("/maintenance", headers=headers, json=payload)
    second = client.post("/maintenance", headers=headers, json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["duplicate"] is True

    assert (
        first.json()["ticket"]["ticket_id"]
        == second.json()["ticket"]["ticket_id"]
    )


def test_maintenance_idempotency_conflict(client):
    headers = {"Idempotency-Key": "mt-conflict-001"}

    first = client.post(
        "/maintenance",
        headers=headers,
        json={
            "guest_id": "GUEST101",
            "room_number": 402,
            "issue": "Air conditioner is not cooling"
        }
    )

    second = client.post(
        "/maintenance",
        headers=headers,
        json={
            "guest_id": "GUEST101",
            "room_number": 402,
            "issue": "Bathroom light is not working"
        }
    )

    assert first.status_code == 200
    assert second.status_code == 409


def test_guest_cannot_create_request_for_another_room(client):
    response = client.post(
        "/housekeeping",
        headers={"Idempotency-Key": "wrong-room-001"},
        json={
            "guest_id": "GUEST101",
            "room_number": 403,
            "request": "Please send fresh towels"
        }
    )

    assert response.status_code == 403


def test_guest_cannot_access_another_guests_ticket(client):
    created = client.post(
        "/housekeeping",
        headers={"Idempotency-Key": "ownership-001"},
        json={
            "guest_id": "GUEST101",
            "room_number": 402,
            "request": "Please send fresh towels"
        }
    )

    ticket_id = created.json()["ticket"]["ticket_id"]

    response = client.get(
        f"/services/{ticket_id}",
        params={"guest_id": "GUEST102"}
    )

    assert response.status_code == 403


def test_ticket_cancellation(client):
    created = client.post(
        "/housekeeping",
        headers={"Idempotency-Key": "cancel-001"},
        json={
            "guest_id": "GUEST101",
            "room_number": 402,
            "request": "Please send fresh towels"
        }
    )

    ticket_id = created.json()["ticket"]["ticket_id"]

    response = client.patch(
        f"/services/{ticket_id}/cancel",
        json={"guest_id": "GUEST101"}
    )

    assert response.status_code == 200
    assert response.json()["ticket"]["status"] == "CANCELLED"


def test_ticket_escalation(client):
    created = client.post(
        "/maintenance",
        headers={"Idempotency-Key": "escalate-001"},
        json={
            "guest_id": "GUEST101",
            "room_number": 402,
            "issue": "Air conditioner is not cooling"
        }
    )

    ticket_id = created.json()["ticket"]["ticket_id"]

    response = client.post(
        f"/services/{ticket_id}/escalate",
        json={
            "guest_id": "GUEST101",
            "reason": "Issue requires urgent attention"
        }
    )

    assert response.status_code == 200
    assert response.json()["ticket"]["status"] == "ESCALATED"
