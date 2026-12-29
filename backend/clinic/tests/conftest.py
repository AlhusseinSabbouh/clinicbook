from datetime import date, time

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from clinic.models import Doctor, Patient, Schedule

# A Monday far in the future, so "must be in the future" rules never interfere.
MONDAY = date(2035, 1, 1)


def make_patient(username):
    user = get_user_model().objects.create_user(username)
    return Patient.objects.create(user=user, phone="555-0100", date_of_birth=date(1990, 1, 1))


@pytest.fixture
def doctor(db):
    """Works on Mondays from 09:00 to 12:00."""
    doctor = Doctor.objects.create(name="Dr. Test", specialty="general")
    Schedule.objects.create(
        doctor=doctor, weekday=MONDAY.weekday(), start_time=time(9), end_time=time(12)
    )
    return doctor


@pytest.fixture
def doctor_user(doctor):
    """The login of the doctor above."""
    doctor.user = get_user_model().objects.create_user("doctor")
    doctor.save()
    return doctor.user


@pytest.fixture
def patient(db):
    return make_patient("patient")


@pytest.fixture
def other_patient(db):
    return make_patient("other")


@pytest.fixture
def client_for():
    """Return an API client signed in as the given user."""

    def _client_for(user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    return _client_for
