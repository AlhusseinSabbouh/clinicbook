"""Module 02: can a doctor confirm an appointment, and nobody else?

Run it in a terminal in your clinicbook folder:

    python checks/check_02.py
"""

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


def login_of(doctor):
    doctor.user = get_user_model().objects.create_user(f"login-{doctor.id}")
    doctor.save()
    return doctor.user


def confirm(user, appointment):
    return client(user).post(f"/api/appointments/{appointment.id}/confirm/")


def setting(status="scheduled", start=None):
    doctor = make_doctor()
    mine = make_appointment(doctor, make_patient(), start or at(9), status=status)
    return login_of(doctor), mine


def endpoint_works():
    """An answer like 404 only counts when the endpoint exists."""
    doctor = make_doctor("Dr. Probe")
    probe = make_appointment(doctor, make_patient("probe"), at(9))
    return confirm(login_of(doctor), probe).status_code < 300


def not_confirmed(user, appointment, wanted=None):
    before = appointment.status
    if not endpoint_works():
        return "The first rule must pass before this one counts"
    response = confirm(user, appointment)
    appointment.refresh_from_db()
    if appointment.status != before:
        return f"The status is now '{appointment.status}'"
    if wanted:
        return response.status_code == wanted or f"The answer was {response.status_code}"
    return refused(response)


@check("A doctor can confirm a pending appointment")
def _():
    user, mine = setting()
    result = accepted(confirm(user, mine))
    if result is not True:
        return result
    mine.refresh_from_db()
    return mine.status == "confirmed" or f"The status is '{mine.status}'"


@check("Another doctor's appointment looks as if it does not exist (404)")
def _():
    _user, mine = setting()
    return not_confirmed(login_of(make_doctor("Dr. Other")), mine, wanted=404)


@check("A patient cannot confirm (403), not even their own appointment")
def _():
    _user, mine = setting()
    return not_confirmed(mine.patient.user, mine, wanted=403)


@check("A cancelled or completed appointment cannot be confirmed")
def _():
    user, cancelled = setting("cancelled")
    completed = make_appointment(cancelled.doctor, cancelled.patient, at(11), status="completed")
    first = not_confirmed(user, cancelled)
    if first is not True:
        return first
    response = confirm(user, completed)
    completed.refresh_from_db()
    return refused(response) if completed.status == "completed" else "A completed one changed"


@check("A confirmed appointment cannot be confirmed again")
def _():
    return not_confirmed(*setting("confirmed"))


@check("An appointment that has already started cannot be confirmed")
def _():
    return not_confirmed(*setting(start=timezone.now() - timedelta(minutes=5)))


@check("The patient can still cancel a confirmed appointment")
def _():
    _user, mine = setting("confirmed")
    result = accepted(client(mine.patient.user).post(f"/api/appointments/{mine.id}/cancel/"))
    if result is not True:
        return result
    mine.refresh_from_db()
    return mine.status == "cancelled" or f"The status is '{mine.status}'"


sys.exit(run_checks())
