"""Module 06: do the reports still return exactly the same results after the clean-up?

Run it in a terminal in your clinicbook folder:

    python checks/check_06.py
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


def report(period, day=MONDAY):
    doctor = make_doctor(periods=((0, 9, 12), (1, 10, 12)))
    Schedule.objects.filter(doctor=doctor, weekday=1).update(end_time=time(12, 30))
    patient, tuesday = make_patient(), MONDAY + timedelta(days=1)
    make_appointment(doctor, patient, at(9), status="confirmed")
    make_appointment(doctor, patient, at(10, day=tuesday), "follow_up")
    make_appointment(doctor, patient, at(11, day=tuesday), "follow_up", "cancelled")
    staff = get_user_model().objects.create_superuser("check-staff", password="x")
    url = f"/api/doctors/{doctor.id}/report/?period={period}&date={day}"
    return client(staff).get(url).json()


def same(found, wanted):
    changed = {k: found.get(k, "missing") for k in {*found, *wanted} if found.get(k) != wanted.get(k)}
    return found == wanted or f"Different now: {changed}"


@check("Day report: every value is the same as before")
def _():
    return same(report("day"), {
        "date": "2035-01-01", "doctor": "Dr. Check", "total_slots": 12, "booked_slots": 2,
        "free_slots": 10, "appointments": 1, "utilisation": 16.7,
    })


@check("Week report: every value is the same as before")
def _():
    return same(report("week"), {
        "from": "2035-01-01", "to": "2035-01-07", "doctor": "Dr. Check", "total_slots": 22,
        "booked_slots": 3, "free_slots": 19, "appointments": 2, "cancelled": 1, "utilisation": 13,
    })


@check("Day report on a day off: zero, and no error")
def _():
    return same(report("day", MONDAY + timedelta(days=2)), {
        "date": "2035-01-03", "doctor": "Dr. Check", "total_slots": 0, "booked_slots": 0,
        "free_slots": 0, "appointments": 0, "utilisation": 0,
    })


sys.exit(run_checks())
