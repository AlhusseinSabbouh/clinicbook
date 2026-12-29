"""Module 03: can a patient move an appointment, and are all rules kept?

Run it in a terminal in your clinicbook folder:

    python checks/check_03.py


The task does not say which address to use, so yours may be different.
Change these three lines to match YOUR design:
"""

ADDRESS = "/api/appointments/{id}/reschedule/"  # {id} is the number of the appointment
METHOD = "post"  # post, patch or put
FIELD = "start"  # the name of the field that holds the new time

import os
import subprocess
import sys
from pathlib import Path

# ---------- Start: use the project's own Python ----------
sys.dont_write_bytecode = True
BACKEND = Path.cwd() / "backend"
PYTHON = BACKEND / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
if not PYTHON.exists():
    sys.exit("Open a terminal in the clinicbook folder, run setup first, then start this file again.")
if os.environ.get("CLINICBOOK_CHECK") != "1":
    env = {**os.environ, "CLINICBOOK_CHECK": "1"}
    sys.exit(subprocess.run([PYTHON, __file__], env=env).returncode)

sys.path.insert(0, str(BACKEND))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
import django  # noqa: E402

django.setup()

import logging  # noqa: E402
from datetime import date, datetime, time, timedelta  # noqa: E402

from django.contrib.auth import get_user_model  # noqa: E402
from django.db import transaction  # noqa: E402
from django.test.utils import get_runner, setup_test_environment  # noqa: E402
from django.utils import timezone  # noqa: E402
from rest_framework.test import APIClient  # noqa: E402

from clinic.models import Appointment, Doctor, Patient, Schedule  # noqa: E402

logging.disable(logging.CRITICAL)
MONDAY = date(2035, 1, 1)  # Far in the future, so "must be in the future" never gets in the way.
LENGTH = {"follow_up": 15, "consultation": 30, "procedure": 60}
CHECKS = []


def check(rule):
    """Register one rule. The function returns True, or a sentence that says what happened."""
    return lambda function: CHECKS.append((rule, function))


def at(hour, minute=0, day=MONDAY):
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


def make_doctor(name="Dr. Check", specialty="general", periods=((0, 9, 12),), active=True):
    doctor = Doctor.objects.create(name=name, specialty=specialty, is_active=active)
    for weekday, start, end in periods:
        Schedule.objects.create(
            doctor=doctor, weekday=weekday, start_time=time(start), end_time=time(end)
        )
    return doctor


def make_patient(name="check"):
    user = get_user_model().objects.create_user(name)
    return Patient.objects.create(user=user, phone="555-0100", date_of_birth=date(1990, 1, 1))


def make_appointment(doctor, patient, start, visit="consultation", status="scheduled"):
    end = start + timedelta(minutes=LENGTH[visit])
    return Appointment.objects.create(
        doctor=doctor, patient=patient, visit_type=visit, start=start, end=end, status=status
    )


def client(user):
    api = APIClient(raise_request_exception=False)
    api.force_authenticate(user)
    return api


def book(patient, doctor, start, visit="consultation"):
    data = {"doctor": doctor.id, "visit_type": visit, "start": start.isoformat()}
    return client(patient.user).post("/api/appointments/", data)


def refused(response):
    """Any clear refusal is fine. A crash (500) is not."""
    return 400 <= response.status_code < 500 or f"The answer was {response.status_code}"


def accepted(response):
    return response.status_code < 300 or f"The answer was {response.status_code}"


def run_checks():
    setup_test_environment()
    runner = get_runner(django.conf.settings)(verbosity=0, interactive=False)
    databases = runner.setup_databases()  # An empty database in memory. Your data is not touched.
    sys.stdout.reconfigure(errors="replace")
    good = 0
    print()
    for rule, function in CHECKS:
        try:
            with transaction.atomic():
                result = function()
                transaction.set_rollback(True)
        except AssertionError as error:
            result = str(error)
        except Exception as error:
            result = f"{type(error).__name__}: {error}"
        good += result is True
        print(f"  {'OK ' if result is True else 'NO '}  {rule}")
        if result is not True:
            print(f"         {result or 'It behaves differently'}")
    runner.teardown_databases(databases)
    print(f"\n  {good} of {len(CHECKS)} rules hold.")
    print("  These checks look at what the app does, not at how you wrote it.\n")
    return good != len(CHECKS)


# ---------- The rules ----------


def move(patient, appointment, start):
    call = getattr(client(patient.user), METHOD.lower())
    return call(ADDRESS.format(id=appointment.id), {FIELD: start.isoformat()})


def setting(hours_away=48, **extra):
    doctor, patient = make_doctor(), make_patient()
    start = timezone.now() + timedelta(hours=hours_away)
    return doctor, patient, make_appointment(doctor, patient, start, **extra)


def not_moved(response, appointment):
    before = appointment.start
    appointment.refresh_from_db()
    if appointment.start != before:
        return "The appointment was moved"
    if response.status_code == 404 and not address_works():
        return "Is ADDRESS right? The first rule must pass before this one counts"
    return refused(response)


def address_works():
    doctor, patient = make_doctor("Dr. Probe"), make_patient("probe")
    mine = make_appointment(doctor, patient, timezone.now() + timedelta(hours=48))
    return move(patient, mine, at(11)).status_code < 300


@check("A patient can move an appointment. It keeps its id, doctor, type and reason")
def _():
    doctor, patient, mine = setting()
    Appointment.objects.filter(pk=mine.pk).update(reason="Back pain")
    result = accepted(move(patient, mine, at(9)))
    if result is not True:
        return f"{result}. Are ADDRESS, METHOD and FIELD right?"
    found = list(Appointment.objects.values_list("id", "doctor", "visit_type", "reason", "status"))
    if found != [(mine.id, doctor.id, "consultation", "Back pain", "scheduled")]:
        return f"Found: {found}"
    mine.refresh_from_db()
    return mine.start == at(9) or f"The start is {mine.start}"


@check("The end moves together with the start")
def _():
    _doctor, patient, mine = setting()
    move(patient, mine, at(9))
    mine.refresh_from_db()
    return mine.end == at(9, 30) or f"The end is {mine.end}"


@check("Another patient's appointment looks as if it does not exist (404)")
def _():
    _doctor, _patient, mine = setting()
    if not address_works():
        return "Is ADDRESS right? The first rule must pass before this one counts"
    response = move(make_patient("other"), mine, at(9))
    return response.status_code == 404 or f"The answer was {response.status_code}"


@check("A cancelled or completed appointment cannot be moved")
def _():
    doctor, patient, cancelled = setting(status="cancelled")
    completed = make_appointment(doctor, patient, at(11), status="completed")
    first = not_moved(move(patient, cancelled, at(9)), cancelled)
    return first if first is not True else not_moved(move(patient, completed, at(9)), completed)


@check("A confirmed appointment can be moved, and is pending again")
def _():
    _doctor, patient, mine = setting(status="confirmed")
    result = accepted(move(patient, mine, at(9)))
    if result is not True:
        return result
    mine.refresh_from_db()
    if mine.start != at(9):
        return f"The start is {mine.start}"
    return mine.status == "scheduled" or f"The status is '{mine.status}'"


@check("Less than 24 hours before the CURRENT start it cannot be moved")
def _():
    _doctor, patient, mine = setting(hours_away=23)
    return not_moved(move(patient, mine, at(9)), mine)


@check("More than 24 hours before the current start it can be moved")
def _():
    _doctor, patient, mine = setting(hours_away=25)
    return accepted(move(patient, mine, at(9)))


@check("The new time must be inside the doctor's working hours")
def _():
    _doctor, patient, mine = setting()
    return not_moved(move(patient, mine, at(20)), mine)


@check("The new time must not be taken")
def _():
    doctor, patient, mine = setting()
    make_appointment(doctor, make_patient("other"), at(9))
    return not_moved(move(patient, mine, at(9)), mine)


sys.exit(run_checks())
