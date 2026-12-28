from datetime import datetime, time

import pytest
from django.utils import timezone

from clinic.models import Appointment
from clinic.services import book_appointment
from clinic.tests.conftest import MONDAY


def at(hour, minute=0):
    return timezone.make_aware(datetime.combine(MONDAY, time(hour, minute)))


@pytest.fixture
def appointment(doctor, patient):
    return book_appointment(patient=patient, doctor=doctor, visit_type="consultation", start=at(10))


def test_patient_can_book(client_for, doctor, patient):
    response = client_for(patient.user).post(
        "/api/appointments/",
        {"doctor": doctor.id, "visit_type": "consultation", "start": at(9).isoformat()},
    )

    assert response.status_code == 201
    assert response.json()["doctor_name"] == "Dr. Test"
    assert Appointment.objects.get().end == at(9, 30)


def test_same_time_cannot_be_booked_twice(client_for, doctor, appointment, other_patient):
    response = client_for(other_patient.user).post(
        "/api/appointments/",
        {"doctor": doctor.id, "visit_type": "consultation", "start": at(10).isoformat()},
    )

    assert response.status_code == 409


def test_list_shows_only_my_appointments(client_for, appointment, other_patient):
    assert client_for(other_patient.user).get("/api/appointments/").json() == []


def test_patient_can_cancel(client_for, appointment, patient):
    response = client_for(patient.user).post(f"/api/appointments/{appointment.id}/cancel/")

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


def test_cannot_cancel_another_patients_appointment(client_for, appointment, other_patient):
    response = client_for(other_patient.user).post(f"/api/appointments/{appointment.id}/cancel/")

    assert response.status_code == 404
    appointment.refresh_from_db()
    assert appointment.status == "scheduled"


def test_cannot_cancel_twice(client_for, appointment, patient):
    client = client_for(patient.user)
    client.post(f"/api/appointments/{appointment.id}/cancel/")

    assert client.post(f"/api/appointments/{appointment.id}/cancel/").status_code == 409
