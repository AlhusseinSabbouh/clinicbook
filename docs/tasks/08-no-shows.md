# Task 08: Handle patients who do not come

## Why

Patients who miss appointments without cancelling waste time that others need.

## Core

1. An appointment that is still pending (`scheduled`) or `confirmed` 30 minutes or more after its
   start becomes `no_show`.
2. Staff run this with the command `python manage.py mark_no_shows`. It prints how many appointments
   it changed. Running it twice does no harm.
3. A patient with 3 or more no-shows in the last 90 days cannot book online. They see: "Please call
   the clinic to book."
4. Completed and cancelled appointments never change.

## Extra, if you have time

- Doctors can cancel their own pending and confirmed appointments on "My schedule", before the start.
- `mark_no_shows --dry-run` prints the number without changing anything.
- "My appointments" explains what a no-show means.
- Patients with 2 no-shows see a friendly warning before they book.

## Not included

Fees, messages to patients, and letting staff lift the block.
