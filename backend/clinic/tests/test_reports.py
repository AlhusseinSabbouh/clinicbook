from django.contrib.auth import get_user_model

from clinic.services import book_appointment, get_free_slots
from clinic.tests.conftest import MONDAY


def test_day_report(client_for, doctor, patient):
    staff = get_user_model().objects.create_user("boss", is_staff=True)
    start = get_free_slots(doctor, MONDAY, "consultation")[0]
    book_appointment(patient=patient, doctor=doctor, visit_type="consultation", start=start)

    response = client_for(staff).get(f"/api/doctors/{doctor.id}/report/?period=day&date={MONDAY}")

    assert response.status_code == 200
    body = response.json()
    assert body["total_slots"] == 12
    assert body["booked_slots"] == 2
    assert body["utilisation"] == 16.7


def test_report_is_for_staff_only(client_for, doctor, patient):
    response = client_for(patient.user).get(
        f"/api/doctors/{doctor.id}/report/?period=day&date={MONDAY}"
    )

    assert response.status_code == 403
