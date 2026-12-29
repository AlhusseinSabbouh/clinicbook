"""Module 08: does your no-show feature follow the four core rules?

Run it in a terminal in your clinicbook folder:

    python checks/check_08.py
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
from io import StringIO  # noqa: E402
from unittest.mock import patch  # noqa: E402

from django.core.management import call_command  # noqa: E402

NOW = timezone.now().replace(microsecond=0)


def mark():
    out = StringIO()
    with patch("django.utils.timezone.now", return_value=NOW):
        call_command("mark_no_shows", stdout=out)
    return out.getvalue()


def status_after(minutes, status="scheduled"):
    """The status of an appointment that started this many minutes ago, after the command ran."""
    start = NOW - timedelta(minutes=minutes)
    mine = make_appointment(make_doctor(), make_patient(), start, status=status)
    mark()
    mine.refresh_from_db()
    return mine.status


def is_status(found, wanted):
    return found == wanted or f"The status is '{found}'"


def booking_after(*days_ago, status="no_show", other=False):
    """Book after one missed appointment for each number of days."""
    doctor, patient = make_doctor(), make_patient()
    for days in days_ago:
        make_appointment(doctor, patient, NOW - timedelta(days=days), status=status)
    return book(make_patient("other") if other else patient, doctor, at(9))


@check("Rule 1: 31 minutes after the start it becomes a no-show")
def _():
    return is_status(status_after(31), "no_show")


@check("Rule 1: a confirmed appointment also becomes a no-show")
def _():
    return is_status(status_after(31, "confirmed"), "no_show")


@check("Rule 1: exactly 30 minutes after the start it becomes a no-show")
def _():
    return is_status(status_after(30), "no_show")


@check("Rule 1: 29 minutes after the start it does not change")
def _():
    return is_status(status_after(29), "scheduled")


@check("Rule 2: the command prints how many it changed")
def _():
    doctor, patient = make_doctor(), make_patient()
    for hours in (2, 3):
        make_appointment(doctor, patient, NOW - timedelta(hours=hours))
    text = mark()
    return "2" in text or f"It printed: {text.strip() or 'nothing'}"


@check("Rule 2: running it twice does no harm")
def _():
    mine = make_appointment(make_doctor(), make_patient(), NOW - timedelta(hours=2))
    mark(), mark()
    mine.refresh_from_db()
    return is_status(mine.status, "no_show")


@check("Rule 3: with 3 no-shows in 90 days, booking is refused with the right message")
def _():
    response = booking_after(5, 20, 80)
    if refused(response) is not True:
        return refused(response)
    text = response.content.decode()
    return "Please call the clinic to book." in text or f"The message was {text}"


@check("Rule 3: with 2 no-shows, booking works")
def _():
    return accepted(booking_after(5, 20))


@check("Rule 3: a no-show older than 90 days does not count")
def _():
    return accepted(booking_after(5, 20, 91))


@check("Rule 3: cancelled appointments do not count as no-shows")
def _():
    return accepted(booking_after(5, 20, 80, status="cancelled"))


@check("Rule 3: other patients can still book")
def _():
    return accepted(booking_after(5, 20, 80, other=True))


@check("Rule 4: a completed appointment never changes")
def _():
    return is_status(status_after(120, "completed"), "completed")


@check("Rule 4: a cancelled appointment never changes")
def _():
    return is_status(status_after(120, "cancelled"), "cancelled")


@check("The migration is not missing")
def _():
    try:
        call_command("makemigrations", check=True, dry_run=True, stdout=StringIO())
    except SystemExit:
        return "Run makemigrations in the backend folder"
    return True


sys.exit(run_checks())
