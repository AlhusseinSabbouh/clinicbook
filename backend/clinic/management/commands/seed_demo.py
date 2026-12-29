from datetime import date, datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from clinic.models import Appointment, Doctor, Patient, Schedule
from clinic.services import VISIT_DURATIONS

PASSWORD = "demo12345"

# id, username, name, specialty, bio
DOCTORS = [
    (1, "amal", "Dr. Amal Haddad", "general", "Family medicine and routine check-ups"),
    (2, "karim", "Dr. Karim Nasser", "cardiology", "Heart rhythm and blood pressure"),
    (3, "layla", "Dr. Layla Farouk", "pediatrics", "Children from birth to 16 years"),
    (4, "omar", "Dr. Omar Saleh", "dermatology", "Skin conditions and minor procedures"),
]

# doctor id -> list of (weekdays, start, end); 0 = Monday
SCHEDULES = {
    1: [([0, 1, 2, 3, 6], time(9), time(17))],
    2: [([0, 2, 6], time(10), time(16))],
    3: [([1, 3], time(9), time(15)), ([0, 2], time(9), time(12)), ([0, 2], time(16), time(20))],
    4: [([1, 3, 5], time(12), time(18))],
}

PATIENTS = [
    ("sara", "Sara", "Mansour", "555-0101", date(1990, 4, 12)),
    ("yusuf", "Yusuf", "Amin", "555-0102", date(1984, 11, 3)),
    ("nora", "Nora", "Khalil", "555-0103", date(2001, 7, 25)),
]


class Command(BaseCommand):
    help = "Create invented demo data. Does nothing if doctors already exist."

    @transaction.atomic
    def handle(self, *args, **options):
        if Doctor.objects.exists():
            self.stdout.write("Demo data is already there.")
            return
        user_model = get_user_model()
        user_model.objects.create_superuser("staff", "staff@example.com", PASSWORD)
        patients = []
        for username, first, last, phone, born in PATIENTS:
            user = user_model.objects.create_user(
                username, f"{username}@example.com", PASSWORD, first_name=first, last_name=last
            )
            patients.append(Patient.objects.create(user=user, phone=phone, date_of_birth=born))
        for pk, username, name, specialty, bio in DOCTORS:
            user = user_model.objects.create_user(
                username, f"{username}@example.com", PASSWORD, first_name=name
            )
            Doctor.objects.create(pk=pk, user=user, name=name, specialty=specialty, bio=bio)
        for doctor_id, periods in SCHEDULES.items():
            for weekdays, start, end in periods:
                for weekday in weekdays:
                    Schedule.objects.create(
                        doctor_id=doctor_id, weekday=weekday, start_time=start, end_time=end
                    )
        self._appointments(patients)
        self.stdout.write(self.style.SUCCESS("Demo data created."))

    def _appointments(self, patients):
        sara, yusuf, nora = patients
        today = timezone.localdate()
        scheduled, completed, cancelled = (
            Appointment.Status.SCHEDULED,
            Appointment.Status.COMPLETED,
            Appointment.Status.CANCELLED,
        )
        # patient, doctor id, weekday, weeks from now, start, visit type, status, reason
        rows = [
            (sara, 1, 0, 1, time(10), "consultation", scheduled, "Yearly check-up"),
            (sara, 4, 3, 1, time(14), "procedure", scheduled, "Mole removal"),
            (sara, 2, 2, 2, time(11), "follow_up", cancelled, "Blood pressure results"),
            (sara, 1, 1, -2, time(9, 30), "consultation", completed, "Back pain"),
            (yusuf, 1, 0, 1, time(13), "procedure", scheduled, "Minor wound care"),
            (yusuf, 2, 0, 1, time(10, 30), "consultation", scheduled, "Chest discomfort"),
            (yusuf, 3, 1, 1, time(9), "consultation", scheduled, "Vaccination for child"),
            (nora, 4, 1, 1, time(12), "follow_up", scheduled, "Eczema follow-up"),
            (nora, 2, 6, 1, time(15), "consultation", scheduled, "Palpitations"),
            (nora, 1, 2, -1, time(16), "follow_up", completed, "Test results"),
        ]
        monday = today - timedelta(days=today.weekday())
        for patient, doctor_id, weekday, weeks, start_time, visit_type, status, reason in rows:
            day = monday + timedelta(weeks=weeks, days=weekday)
            start = timezone.make_aware(datetime.combine(day, start_time))
            Appointment.objects.create(
                patient=patient,
                doctor_id=doctor_id,
                visit_type=visit_type,
                start=start,
                end=start + VISIT_DURATIONS[visit_type],
                status=status,
                reason=reason,
            )
