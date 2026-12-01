"""Platform-specific, temporary power requests. No persistent policy edits."""
import ctypes
import subprocess
import sys
import time


def backend(platform: str) -> str:
    if platform.startswith("linux"):
        return "linux"
    if platform == "darwin":
        return "macos"
    if platform == "win32":
        return "windows"
    raise ValueError(f"Unsupported platform: {platform}")


def hold_command(platform: str, seconds: int) -> list[str]:
    name = backend(platform)
    if name == "linux":
        return ["systemd-inhibit", "--what=handle-lid-switch:sleep:idle",
                "--mode=block", "--who=LidReach",
                "--why=Temporary remote access session", "sleep", str(seconds)]
    if name == "macos":
        return ["caffeinate", "-is", "-t", str(seconds)]
    raise ValueError("Windows uses a native power request")


def windows_hold(seconds: int) -> None:
    # Thread-scoped request: prevents idle sleep, not explicit lid sleep.
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    request = kernel32.SetThreadExecutionState
    request.argtypes = [ctypes.c_uint32]
    request.restype = ctypes.c_uint32
    continuous = 0x80000000
    system_required = 0x00000001
    previous = request(continuous | system_required)
    if not previous:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        deadline = time.monotonic() + seconds
        while (remaining := deadline - time.monotonic()) > 0:
            time.sleep(min(remaining, 1.0))
    finally:
        if not request(continuous | (previous & 0x00000003)):
            print("Warning: could not reset thread power state; process will exit.", file=sys.stderr)


def hold(seconds: int, platform: str = sys.platform) -> int:
    if not 1 <= seconds <= 8 * 3600:
        raise ValueError("Session duration must be 1 second to 8 hours")
    if backend(platform) == "windows":
        windows_hold(seconds)
        return 0
    return subprocess.run(hold_command(platform, seconds), check=False).returncode
