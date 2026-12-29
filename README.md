# ClinicBook

A small appointment-booking app: patients choose a doctor, book a free time and cancel it.
Doctors see their own appointments.
It is a practice project. All names and data are invented.

**Stack:** Django REST Framework and SQLite in `backend/`, Vue 3 and Vite in `frontend/`.

## Before you start

Install these three tools:

| Tool | Version | Windows | macOS |
|---|---|---|---|
| [Git](https://git-scm.com/downloads) | any recent | `winget install Git.Git` | `brew install git` |
| [Python](https://www.python.org/downloads/) | 3.11 or newer | `winget install Python.Python.3.13` | `brew install python@3.13` |
| [Node.js](https://nodejs.org/) | 24 LTS | `winget install OpenJS.NodeJS.LTS` | `brew install node` |

## Set up and run

| | Windows | macOS and Linux |
|---|---|---|
| Set up, once | double-click `setup.bat` | `bash setup.sh` |
| Run the app | double-click `start.bat` | `bash start.sh` |
| Run all tests | double-click `test.bat` | `bash test.sh` |
| Restore the sample data | double-click `reset.bat` | `bash reset.sh` |

Setup ends with **PASS**, or with **FAIL** and how to fix it. You can run it again at any time.

## Sign in

Everyone's password is `demo12345`.

| Who | Usernames | Where |
|---|---|---|
| Patients | `sara`, `yusuf`, `nora` | the app |
| Doctors | `amal`, `karim`, `layla`, `omar` | the app, on the page "My schedule" |
| Staff | `staff` | the admin address that `start` prints |

## The status of an appointment

| On the screen | In the code | Meaning |
|---|---|---|
| Pending | `scheduled` | Booked. The doctor has not answered yet |
| Confirmed | `confirmed` | The doctor said yes |
| Completed | `completed` | The visit took place. Staff set it in the admin |
| Cancelled | `cancelled` | It does not take place. Its time is free again |

## In the workshop

After an exercise, run its small check, for example `python checks/check_04.py`. It looks at what the
app does, not at how you wrote it.

## Work on a task

Task descriptions are in `docs/tasks/`. Start each one from a clean copy of `main`:

```
git switch main
git switch -c my-task
```

Commit or discard your changes before you switch branches, then run `reset` so that the database
matches the code.

## If your laptop blocks the installation

On GitHub choose **Code > Codespaces > Create codespace on main**. Setup runs by itself in the
browser. When it finishes, run `bash start.sh` in the terminal.
