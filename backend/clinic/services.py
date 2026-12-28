"""Booking rules. Views stay thin and call these functions."""

from datetime import date, datetime, timedelta

from django.db import transaction
from django.utils import timezone

from clinic.exceptions import BookingError
from clinic.models import Appointment, Doctor, Patient, Schedule

SLOT_STEP = timedelta(minutes=15)

VISIT_DURATIONS = {
    Appointment.VisitType.FOLLOW_UP: timedelta(minutes=15),
    Appointment.VisitType.CONSULTATION: timedelta(minutes=30),
    Appointment.VisitType.PROCEDURE: timedelta(minutes=60),
}


def get_free_slots(doctor: Doctor, day: date, visit_type: str) -> list[datetime]:
    """Return every start time on `day` at which the visit fits."""
    try:
        schedule = Schedule.objects.get(doctor=doctor, weekday=day.weekday())
    except Schedule.DoesNotExist:
        return []

    duration = VISIT_DURATIONS[visit_type]
    opening = timezone.make_aware(datetime.combine(day, schedule.start_time))
    closing = timezone.make_aware(datetime.combine(day, schedule.end_time))
    busy = list(
        Appointment.objects.filter(doctor=doctor, start__lt=closing, end__gt=opening)
        .exclude(status=Appointment.Status.CANCELLED)
        .values_list("start", "end")
    )

    slots = []
    now = timezone.now()
    start = opening
    while start + duration <= closing:
        end = start + duration
        is_busy = any(start < busy_end and end > busy_start for busy_start, busy_end in busy)
        if start > now and not is_busy:
            slots.append(start)
        start += SLOT_STEP
    return slots


def is_within_working_hours(doctor: Doctor, start: datetime, end: datetime) -> bool:
    local_start, local_end = timezone.localtime(start), timezone.localtime(end)
    if local_start.date() != local_end.date():
        return False
    return Schedule.objects.filter(
        doctor=doctor,
        weekday=local_start.weekday(),
        start_time__lte=local_start.time(),
        end_time__gte=local_end.time(),
    ).exists()


def is_slot_taken(doctor: Doctor, start: datetime) -> bool:
    return (
        Appointment.objects.filter(doctor=doctor, start=start)
        .exclude(status=Appointment.Status.CANCELLED)
        .exists()
    )


@transaction.atomic
def book_appointment(
    *, patient: Patient, doctor: Doctor, visit_type: str, start: datetime, reason: str = ""
) -> Appointment:
    end = start + VISIT_DURATIONS[visit_type]
    if start <= timezone.now():
        raise BookingError("Please choose a time in the future.")
    if not is_within_working_hours(doctor, start, end):
        raise BookingError("The doctor is not working at this time.")
    if is_slot_taken(doctor, start):
        raise BookingError("This time has just been taken. Please choose another one.")
    return Appointment.objects.create(
        patient=patient,
        doctor=doctor,
        visit_type=visit_type,
        start=start,
        end=end,
        reason=reason,
    )


def cancel_appointment(appointment: Appointment) -> Appointment:
    if appointment.status != Appointment.Status.SCHEDULED:
        raise BookingError("Only scheduled appointments can be cancelled.")
    if appointment.start <= timezone.now():
        raise BookingError("This appointment has already started.")
    appointment.status = Appointment.Status.CANCELLED
    appointment.save(update_fields=["status"])
    return appointment
