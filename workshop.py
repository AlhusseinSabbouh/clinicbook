"""Set up and run ClinicBook. Uses only built-in Python, so it works before anything is installed.

    python workshop.py setup    install everything, create sample data, run the tests
    python workshop.py start    run the backend and the frontend together
    python workshop.py test     run all tests
    python workshop.py reset    restore the sample data (your code is not touched)
"""

import argparse
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV = BACKEND / ".venv"
DATABASE = BACKEND / "db.sqlite3"
LOG = ROOT / "setup.log"
WINDOWS = os.name == "nt"
MAC = sys.platform == "darwin"
PYTHON = VENV / ("Scripts/python.exe" if WINDOWS else "bin/python")
VITE = FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"

INSTALL_HELP = {
    "Python": ("winget install Python.Python.3.13", "brew install python@3.13", "https://www.python.org/downloads/"),
    "Node.js": ("winget install OpenJS.NodeJS.LTS", "brew install node", "https://nodejs.org/"),
    "Git": ("winget install Git.Git", "brew install git", "https://git-scm.com/downloads"),
}
NETWORK_HELP = (
    "Check your internet connection, then run setup again.\n"
    "On a company network, try a phone hotspot: a proxy or VPN may be blocking downloads."
)


class SetupError(Exception):
    def __init__(self, problem, fix):
        super().__init__(problem)
        self.fix = fix


# ---------- helpers ----------


def install_help(tool):
    windows, mac, link = INSTALL_HELP[tool]
    command = windows if WINDOWS else mac if MAC else None
    lines = [f"Install {tool} from {link}"]
    if command:
        lines.append(f"or run:  {command}")
    lines.append("Then close this window, open a new one, and run setup again.")
    return "\n".join(lines)


def run_logged(command, cwd, fix):
    """Run a command quietly. Keep its output in setup.log and show the end of it on failure."""
    with LOG.open("a", encoding="utf-8") as log:
        log.write(f"\n$ {' '.join(map(str, command))}\n")
        result = subprocess.run(
            command,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        log.write(result.stdout)
    if result.returncode != 0:
        tail = "\n".join(result.stdout.strip().splitlines()[-12:])
        raise SetupError(f"The last lines were:\n{tail}", fix)


def npm():
    path = shutil.which("npm")
    if not path:
        raise SetupError("npm was not found.", install_help("Node.js"))
    return path


def manage(*arguments, fix="Send setup.log to the workshop help desk."):
    run_logged([PYTHON, "manage.py", *arguments], BACKEND, fix)


def require_setup():
    if not PYTHON.exists() or not VITE.exists():
        raise SetupError("ClinicBook is not set up yet.", "Run setup first.")


# ---------- setup steps ----------


def check_tools():
    if sys.version_info < (3, 11):
        raise SetupError(
            f"Python 3.11 or newer is needed. This is {sys.version.split()[0]}.",
            install_help("Python"),
        )
    if not shutil.which("git"):
        raise SetupError("Git was not found.", install_help("Git"))
    node = shutil.which("node")
    if not node:
        raise SetupError("Node.js was not found.", install_help("Node.js"))
    version = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    match = re.match(r"v(\d+)\.(\d+)", version)
    major, minor = (int(match[1]), int(match[2])) if match else (0, 0)
    if not ((major == 22 and minor >= 12) or major == 24 or major >= 26):
        raise SetupError(
            f"Node.js 24 LTS is recommended (22.12 or newer, 24, or 26 work). This is {version}.",
            install_help("Node.js"),
        )
    npm()


def create_environment():
    if PYTHON.exists():
        works = subprocess.run([PYTHON, "-m", "pip", "--version"], capture_output=True)
        if works.returncode == 0:
            return
    shutil.rmtree(VENV, ignore_errors=True)
    fix = "Delete the folder backend/.venv and run setup again."
    if sys.platform.startswith("linux"):
        fix = "On Ubuntu or Debian run:  sudo apt install python3-venv\nThen run setup again."
    run_logged([sys.executable, "-m", "venv", VENV], BACKEND, fix)


def install_backend():
    run_logged(
        [PYTHON, "-m", "pip", "install", "--disable-pip-version-check", "-r", "requirements.txt"],
        BACKEND,
        NETWORK_HELP,
    )


def install_frontend():
    run_logged([npm(), "ci", "--no-audit", "--no-fund"], FRONTEND, NETWORK_HELP)


def create_env_file():
    if not (BACKEND / ".env").exists():
        shutil.copyfile(BACKEND / ".env.example", BACKEND / ".env")


def prepare_database():
    create_env_file()
    manage("migrate", "--no-input", fix="Run reset, then run setup again.")
    manage("seed_demo", fix="Run reset, then run setup again.")


def test_backend():
    help_desk = "Send setup.log to the workshop help desk."
    run_logged([PYTHON, "-m", "pytest", "-q"], BACKEND, help_desk)


def test_frontend():
    help_desk = "Send setup.log to the workshop help desk."
    run_logged([npm(), "test"], FRONTEND, help_desk)


# ---------- commands ----------


def setup(_options):
    steps = [
        ("Checking Python, Git and Node.js", check_tools),
        ("Creating the Python environment", create_environment),
        ("Installing backend packages", install_backend),
        ("Installing frontend packages", install_frontend),
        ("Creating the database and sample data", prepare_database),
        ("Running backend tests", test_backend),
        ("Running frontend tests", test_frontend),
    ]
    LOG.write_text(f"Python {sys.version}\nSystem {sys.platform}\n", encoding="utf-8")
    print("\nSetting up ClinicBook. The first time can take a few minutes.\n")
    for number, (title, step) in enumerate(steps, 1):
        print(f"[{number}/{len(steps)}] {title} ... ", end="", flush=True)
        started = time.monotonic()
        try:
            step()
        except SetupError:
            print("FAILED")
            raise
        print(f"OK ({time.monotonic() - started:.0f}s)")
    print("\n" + "=" * 52)
    print("  PASS  -  ClinicBook is ready.")
    print("  Take a screenshot of this and send it to the host.")
    print(f"  Next: {'double-click start.bat' if WINDOWS else 'run  bash start.sh'}")
    print("=" * 52 + "\n")


def test(_options):
    require_setup()
    backend = subprocess.run([PYTHON, "-m", "pytest", "-q"], cwd=BACKEND).returncode
    frontend = subprocess.run([npm(), "test"], cwd=FRONTEND).returncode
    print(f"\nBackend tests:  {'PASS' if backend == 0 else 'FAIL'}")
    print(f"Frontend tests: {'PASS' if frontend == 0 else 'FAIL'}")
    return backend or frontend


def reset(_options):
    require_setup()
    try:
        DATABASE.unlink(missing_ok=True)
    except PermissionError:
        raise SetupError(
            "The database is in use.", "Stop ClinicBook first (Ctrl+C in its window)."
        ) from None
    prepare_database()
    print("The sample data is restored. Your code was not changed.")


def port_is_free(port):
    """A port is free if nobody answers on it and we can listen on it."""
    for family, address in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        try:
            with socket.socket(family) as probe:
                probe.settimeout(0.3)
                if probe.connect_ex((address, port)) == 0:
                    return False
        except OSError:
            continue
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def choose_port(preferred, requested):
    if requested:
        if not port_is_free(requested):
            raise SetupError(f"Port {requested} is already in use.", "Choose another port.")
        return requested
    for port in range(preferred, preferred + 50):
        if port_is_free(port):
            if port != preferred:
                print(f"Port {preferred} is used by another program, so I use {port}.", flush=True)
            return port
    raise SetupError(f"No free port near {preferred}.", "Close other development servers.")


def launch(command, cwd, env):
    options = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
        if WINDOWS
        else {"start_new_session": True}
    )
    return subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, **options)


def stop(process):
    """Stop a server we started, together with its child processes."""
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
    else:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    process.wait(timeout=10)


def http_status(url):
    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except OSError:
        return None


def wait_until_ready(url, expected, processes):
    for _ in range(120):
        if http_status(url) == expected:
            return
        if any(process.poll() is not None for process in processes):
            break
        time.sleep(0.5)
    raise SetupError("ClinicBook did not start.", "Read the messages above, then run setup again.")


def start(options):
    require_setup()
    print("Starting ClinicBook ...", flush=True)
    prepare_database()
    api_port = choose_port(8000, options.api_port)
    web_port = choose_port(5173, options.web_port)
    env = {
        **os.environ,
        "API_PORT": str(api_port),
        "WEB_PORT": str(web_port),
        "PYTHONUNBUFFERED": "1",
    }
    processes = []
    try:
        processes.append(
            launch([PYTHON, "manage.py", "runserver", f"127.0.0.1:{api_port}"], BACKEND, env)
        )
        wait_until_ready(f"http://127.0.0.1:{api_port}/api/me/", 401, processes)
        processes.append(launch([shutil.which("node"), VITE], FRONTEND, env))
        url = f"http://127.0.0.1:{web_port}"
        wait_until_ready(url, 200, processes)
        # 401 through the frontend proves that both servers are up and connected.
        wait_until_ready(f"{url}/api/me/", 401, processes)
        print("\n" + "=" * 52)
        print(f"  ClinicBook:  {url}")
        print(f"  Staff admin: http://127.0.0.1:{api_port}/admin/")
        print("  Patients:    sara, yusuf, nora")
        print("  Doctors:     amal, karim, layla, omar")
        print("  Staff:       staff")
        print("  Password:    demo12345 (for everyone)")
        print("  Stop:        press Ctrl+C in this window")
        print("=" * 52 + "\n", flush=True)
        if options.check:
            print("Start check: PASS")
            return
        if not options.no_browser and not os.environ.get("CODESPACES"):
            webbrowser.open(url)
        while all(process.poll() is None for process in processes):
            time.sleep(0.5)
        raise SetupError("One of the servers stopped.", "Read the messages above, then start again.")
    except KeyboardInterrupt:
        print("\nStopping ClinicBook.")
    finally:
        for process in processes:
            stop(process)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup").set_defaults(action=setup)
    commands.add_parser("test").set_defaults(action=test)
    commands.add_parser("reset").set_defaults(action=reset)
    start_parser = commands.add_parser("start")
    start_parser.set_defaults(action=start)
    start_parser.add_argument("--api-port", type=int)
    start_parser.add_argument("--web-port", type=int)
    start_parser.add_argument("--no-browser", action="store_true")
    start_parser.add_argument("--check", action="store_true", help="start, verify, then stop")
    options = parser.parse_args()
    try:
        return options.action(options) or 0
    except SetupError as error:
        print(f"\nFAIL: {error}\n\nHow to fix it:\n{error.fix}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
