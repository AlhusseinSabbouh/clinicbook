"""Reports for clinic staff."""

from datetime import datetime, timedelta

from django.utils import timezone

from clinic.models import Appointment, Schedule


def day_report(doctor, d):
    """Workload of one doctor on one day."""
    data = {}
    s = Schedule.objects.filter(doctor=doctor, weekday=d.weekday())
    total = 0
    for x in s:
        a = datetime.combine(d, x.start_time)
        b = datetime.combine(d, x.end_time)
        while a + timedelta(minutes=15) <= b:
            total = total + 1
            a = a + timedelta(minutes=15)
    t1 = timezone.make_aware(datetime.combine(d, datetime.min.time()))
    t2 = t1 + timedelta(days=1)
    apps = Appointment.objects.filter(doctor=doctor, start__gte=t1, start__lt=t2)
    used = 0
    n = 0
    for y in apps:
        if y.status != "cancelled":
            n = n + 1
            mins = (y.end - y.start).total_seconds() / 60
            used = used + int(mins / 15)
    data["date"] = d.isoformat()
    data["doctor"] = doctor.name
    data["total_slots"] = total
    data["booked_slots"] = used
    data["free_slots"] = total - used
    data["appointments"] = n
    if total > 0:
        data["utilisation"] = round(used / total * 100, 1)
    else:
        data["utilisation"] = 0
    return data


def week_report(doctor, d):
    """Workload of one doctor in the seven days starting at `d`."""
    data = {}
    total = 0
    used = 0
    n = 0
    c = 0
    for i in range(0, 7):
        dd = d + timedelta(days=i)
        s = Schedule.objects.filter(doctor=doctor, weekday=dd.weekday())
        for x in s:
            a = datetime.combine(dd, x.start_time)
            b = datetime.combine(dd, x.end_time)
            while a + timedelta(minutes=15) <= b:
                total = total + 1
                a = a + timedelta(minutes=15)
        t1 = timezone.make_aware(datetime.combine(dd, datetime.min.time()))
        t2 = t1 + timedelta(days=1)
        apps = Appointment.objects.filter(doctor=doctor, start__gte=t1, start__lt=t2)
        for y in apps:
            if y.status != "cancelled":
                n = n + 1
                mins = (y.end - y.start).total_seconds() / 60
                used = used + int(mins / 15)
            else:
                c = c + 1
    data["from"] = d.isoformat()
    data["to"] = (d + timedelta(days=6)).isoformat()
    data["doctor"] = doctor.name
    data["total_slots"] = total
    data["booked_slots"] = used
    data["free_slots"] = total - used
    data["appointments"] = n
    data["cancelled"] = c
    if total > 0:
        data["utilisation"] = int(used / total * 100)
    else:
        data["utilisation"] = 0
    return data
