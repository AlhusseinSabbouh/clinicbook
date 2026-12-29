# Task 05: Test the booking rules

The clinic wants proof that booking follows these rules. Write the tests first. If a test shows that
the code breaks a rule, fix the code, not the test.

## Rules

1. An appointment starts in the future.
2. The whole appointment fits inside one of the doctor's working periods.
3. A doctor never has two appointments at the same time, not even partly.
4. One appointment may start at the exact minute another one ends.
5. A pending or confirmed appointment blocks its time. A cancelled one does not.
6. Different doctors can have appointments at the same time.

## Visit lengths

Follow-up 15 minutes, consultation 30 minutes, procedure 60 minutes.
