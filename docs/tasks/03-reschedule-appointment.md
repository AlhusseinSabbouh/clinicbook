# Task 03: Reschedule an appointment

## Why

Patients who want another time must cancel and book again. Some lose their place while doing it.

## What we need

A patient can move an appointment to another free time.

## Rules

1. Patients can move only their own appointments. Anyone else's looks like it does not exist.
2. Only an appointment with the status `scheduled` can be moved.
3. It can be moved until 24 hours before its current start. After that the patient must call.
4. The new time follows the same rules as a new booking.
5. The doctor, visit type and reason stay the same, and so does the appointment's id.

## On the screen

"My appointments" shows a **Change time** button on scheduled appointments. The patient picks a day
and a free time, and sees the new time in the list. If it is refused, the patient sees why.

## Not included

Changing the doctor or the visit type, sending messages, and moving appointments as staff.
