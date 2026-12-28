from datetime import timedelta

from clinic.services import book_appointment, get_free_slots
from clinic.tests.conftest import MONDAY


def times(slots):
    return [slot.strftime("%H:%M") for slot in slots]


def test_slots_cover_the_working_period(doctor):
    slots = times(get_free_slots(doctor, MONDAY, "consultation"))

    assert slots[0] == "09:00"
    assert slots[-1] == "11:30"
    assert len(slots) == 11


def test_no_slots_on_a_day_off(doctor):
    assert get_free_slots(doctor, MONDAY + timedelta(days=1), "consultation") == []


def test_booked_time_is_not_offered(doctor, patient):
    first = get_free_slots(doctor, MONDAY, "procedure")[0]
    book_appointment(patient=patient, doctor=doctor, visit_type="procedure", start=first)

    assert times(get_free_slots(doctor, MONDAY, "consultation"))[0] == "10:00"


def test_slots_endpoint_validates_the_date(client_for, patient, doctor):
    response = client_for(patient.user).get(
        f"/api/doctors/{doctor.id}/slots/?date=tomorrow&visit_type=consultation"
    )

    assert response.status_code == 400
