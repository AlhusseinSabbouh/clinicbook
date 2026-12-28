"""Module 04: are the right times offered to Dr. Layla's patients?

Run it in a terminal in your clinicbook folder:

    python checks/check_04.py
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


def slots(doctor, day=MONDAY, visit="consultation"):
    url = f"/api/doctors/{doctor.id}/slots/?date={day}&visit_type={visit}"
    response = client(make_patient().user).get(url)
    if response.status_code != 200:
        raise AssertionError(f"The answer was {response.status_code}")
    return [timezone.localtime(datetime.fromisoformat(s)) for s in response.json()["slots"]]


def split():
    return make_doctor(periods=((0, 9, 12), (0, 16, 20), (1, 9, 15)))


@check("Two working periods: no error")
def _():
    slots(split())
    return True


@check("Morning times are offered")
def _():
    return any(s.hour < 12 for s in slots(split())) or "No time before 12:00"


@check("Evening times are offered too")
def _():
    return any(s.hour >= 16 for s in slots(split())) or "No time from 16:00. Nobody will report this"


@check("Nothing is offered between the two periods")
def _():
    wrong = [f"{s:%H:%M}" for s in slots(split()) if time(11, 30) < s.time() < time(16)]
    return not wrong or f"Offered: {wrong}"


@check("The last consultation starts at 19:30")
def _():
    last = max(slots(split()))
    return last.time() == time(19, 30) or f"The last one starts at {last:%H:%M}"


@check("A time that is already booked in the evening is not offered")
def _():
    doctor = split()
    make_appointment(doctor, make_patient("other"), at(17))
    return at(17) not in slots(doctor) or "17:00 is offered twice"


@check("A day with one period still works, and a day off is empty")
def _():
    doctor = split()
    one = slots(doctor, MONDAY + timedelta(days=1))
    url = f"/api/doctors/{doctor.id}/slots/?date={MONDAY + timedelta(days=2)}&visit_type=follow_up"
    off = client(make_patient("other").user).get(url).json()["slots"]
    return (bool(one) and off == []) or f"One period: {len(one)} times, day off: {len(off)} times"


sys.exit(run_checks())
