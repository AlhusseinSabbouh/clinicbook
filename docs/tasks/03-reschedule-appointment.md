# Task 03: Reschedule an appointment

## Why

Patients who want another time must cancel and book again. Some lose their place while doing it.

## What we need

A patient can move an appointment to another free time.

## Rules

1. Patients can move only their own appointments. Anyone else's looks like it does not exist.
2. Only a pending or confirmed appointment can be moved. A moved one is pending again, because the
   doctor has not seen the new time. (Pending is `scheduled` in the code.)
3. It can be moved until 24 hours before its current start. After that the patient must call.
4. The new time follows the same rules as a new booking.
5. The doctor, visit type and reason stay the same, and so does the appointment's id.

## On the screen

"My appointments" shows a **Change time** button on pending and confirmed appointments. The patient
picks a day and a free time, and sees the new time in the list. If it is refused, the patient sees
why.

## Not included

Changing the doctor or the visit type, sending messages, and moving appointments as staff.
