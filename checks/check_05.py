"""Module 05: does booking follow the six rules? It books through the API, like a stranger would.

Run it in a terminal in your clinicbook folder:

    python checks/check_05.py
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


def second(start, visit="consultation", first=(10, "procedure"), status="scheduled"):
    """One appointment exists (normally 10:00 to 11:00). Another patient tries to book."""
    doctor = make_doctor(periods=((0, 9, 12), (0, 16, 20)))
    make_appointment(doctor, make_patient("first"), at(first[0]), first[1], status)
    return book(make_patient("second"), doctor, start, visit)


@check("Rule 1: a time in the past is refused")
def _():
    now = timezone.localtime()
    doctor = make_doctor(periods=tuple((day, 0, 23) for day in range(7)))
    return refused(book(make_patient(), doctor, at(10, day=now.date() - timedelta(days=7))))


@check("Rule 2: a visit must end before the working period ends")
def _():
    return refused(second(at(11, 45)))


@check("Rule 2: a visit that ends exactly at 12:00 is fine")
def _():
    return accepted(second(at(11, 30)))


@check("Rule 3: the same start is refused")
def _():
    return refused(second(at(10)))


@check("Rule 3: a visit that runs into the other one is refused")
def _():
    return refused(second(at(9, 45)))


@check("Rule 3: a visit that starts during the other one is refused")
def _():
    return refused(second(at(10, 45)))


@check("Rule 3: a visit inside the other one is refused")
def _():
    return refused(second(at(10, 15), "follow_up"))


@check("Rule 3: a visit that covers a shorter one is refused")
def _():
    return refused(second(at(9, 30), "procedure", first=(10, "follow_up")))


@check("Rule 4: ending as the other one starts is allowed")
def _():
    return accepted(second(at(9, 30)))


@check("Rule 4: starting as the other one ends is allowed")
def _():
    return accepted(second(at(11)))


@check("Rule 5: a confirmed appointment blocks its time")
def _():
    return refused(second(at(10), status="confirmed"))


@check("Rule 5: a cancelled appointment does not block its time")
def _():
    return accepted(second(at(10), status="cancelled"))


@check("Rule 6: two doctors can have appointments at the same time")
def _():
    make_appointment(make_doctor("Dr. Other"), make_patient("first"), at(10))
    return accepted(book(make_patient("second"), make_doctor(), at(10)))


sys.exit(run_checks())
