from datetime import datetime, time

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from clinic.models import Doctor
from clinic.services import book_appointment
from clinic.tests.conftest import MONDAY


@pytest.fixture
def appointment(doctor, patient):
    start = timezone.make_aware(datetime.combine(MONDAY, time(10)))
    return book_appointment(
        patient=patient, doctor=doctor, visit_type="consultation", start=start, reason="Cough"
    )


def test_doctor_sees_own_appointments(client_for, doctor_user, appointment):
    response = client_for(doctor_user).get("/api/schedule/")

    assert response.status_code == 200
    [row] = response.json()
    assert (row["id"], row["patient_name"], row["reason"]) == (appointment.id, "patient", "Cough")
    assert (row["status"], row["status_label"]) == ("scheduled", "Pending")


def test_doctor_does_not_see_a_colleagues_appointments(client_for, appointment):
    colleague = get_user_model().objects.create_user("colleague")
    Doctor.objects.create(name="Dr. Colleague", specialty="general", user=colleague)

    assert client_for(colleague).get("/api/schedule/").json() == []


def test_schedule_shows_no_contact_details(client_for, doctor_user, appointment):
    [row] = client_for(doctor_user).get("/api/schedule/").json()

    assert not {"phone", "date_of_birth"} & set(row)


def test_schedule_is_for_doctors_only(client_for, appointment, patient):
    assert client_for(patient.user).get("/api/schedule/").status_code == 403


def test_me_tells_the_app_who_is_a_doctor(client_for, doctor_user, patient):
    assert client_for(doctor_user).get("/api/me/").json()["is_doctor"] is True
    assert client_for(patient.user).get("/api/me/").json()["is_doctor"] is False
