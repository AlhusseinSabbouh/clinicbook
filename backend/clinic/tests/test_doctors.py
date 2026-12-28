from rest_framework.test import APIClient

from clinic.models import Doctor


def test_lists_active_doctors_by_name(client_for, patient, doctor):
    Doctor.objects.create(name="Dr. Alpha", specialty="cardiology")
    Doctor.objects.create(name="Dr. Retired", specialty="general", is_active=False)

    response = client_for(patient.user).get("/api/doctors/")

    assert response.status_code == 200
    assert [d["name"] for d in response.json()] == ["Dr. Alpha", "Dr. Test"]


def test_requires_login(doctor):
    assert APIClient().get("/api/doctors/").status_code == 401
