"""Local command-line interface. No credentials, listeners or policy changes."""
import argparse
import shutil
import socket
import subprocess
import sys

from .power import backend, hold


def minutes(value: str) -> int:
    try:
        n = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Enter a whole number") from exc
    if not 1 <= n <= 480:
        raise argparse.ArgumentTypeError("Choose 1 to 480 minutes")
    return n


def port(value: str) -> int:
    try:
        n = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Enter a TCP port") from exc
    if not 1 <= n <= 65535:
        raise argparse.ArgumentTypeError("Choose a port from 1 to 65535")
    return n


def doctor(local_port: int | None) -> int:
    name = backend(sys.platform)
    print(f"Platform: {name}")
    required = {"linux": "systemd-inhibit", "macos": "caffeinate", "windows": "powercfg"}[name]
    found = shutil.which(required)
    print(f"Power utility: {required} {'found' if found else 'not found'}")
    tailscale = shutil.which("tailscale")
    print(f"Tailscale CLI: {'found' if tailscale else 'not found on PATH'}")
    if tailscale:
        try:
            result = subprocess.run([tailscale, "ip", "-4"], capture_output=True,
                                    text=True, timeout=5, check=False)
            print(f"Tailscale IPv4: {result.stdout.strip() if result.returncode == 0 and result.stdout.strip() else 'unavailable'}")
        except (OSError, subprocess.TimeoutExpired):
            print("Tailscale IPv4: unavailable")
    if local_port is not None:
        try:
            with socket.create_connection(("127.0.0.1", local_port), timeout=2):
                print(f"Local TCP {local_port}: accepting connections")
        except OSError:
            print(f"Local TCP {local_port}: not reachable on loopback")
    if name == "windows":
        print("Set the plugged-in lid action to Do nothing in Power Options before testing.")
        print("A native idle-sleep request does not override that policy.")
    elif name == "macos":
        print("caffeinate does not guarantee closed-lid operation. Test supported clamshell conditions.")
    else:
        print("Use systemd-inhibit --list to inspect existing inhibitors.")
    print("A local check does not verify remote access or display availability.")
    return 0 if found else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lidreach")
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("doctor", help="Inspect local prerequisites")
    inspect.add_argument("--port", type=port, help="Optional loopback TCP check for your desktop server")
    session = commands.add_parser("hold", help="Request a temporary awake session")
    session.add_argument("--minutes", type=minutes, default=60)
    session.add_argument("--confirm", action="store_true", help="Confirm AC power, ventilation and a deliberate awake session")
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            return doctor(args.port)
        if not args.confirm:
            session.error("Use --confirm after connecting AC power and checking ventilation. Stop before unplugging or transporting the laptop.")
        print("Starting a temporary power request. Keep this process running. Ctrl+C stops it.", flush=True)
        print("This does not start a remote desktop server or guarantee closed-lid access.", flush=True)
        return hold(args.minutes * 60)
    except KeyboardInterrupt:
        print("Session stopped.")
        return 130
    except (OSError, ValueError) as exc:
        print(f"LidReach: {exc}", file=sys.stderr)
        return 1
