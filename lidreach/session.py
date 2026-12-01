"""Cancellable power requests. A request is not proof of remote connectivity."""
import ctypes
import os
import signal
import subprocess
import sys
import threading
import time
from .power import backend, hold_command


class Session:
    def __init__(self, platform=sys.platform):
        self.platform = platform
        self.stop_event = threading.Event()
        self.started = threading.Event()
        self.finished = threading.Event()
        self.error = None
        self.deadline = 0.0
        self.thread = None

    def start(self, minutes):
        if self.thread is not None or not isinstance(minutes, int) or not 1 <= minutes <= 480:
            raise ValueError('Choose a duration of 1–480 minutes for a new session.')
        self.deadline = time.monotonic() + minutes * 60
        self.thread = threading.Thread(target=self._run, args=(minutes * 60,), daemon=False)
        self.thread.start()

    def stop(self):
        self.stop_event.set()

    @property
    def remaining(self):
        return max(0, int(self.deadline - time.monotonic()))

    def _run(self, seconds):
        try:
            if backend(self.platform) == 'windows':
                self._windows(seconds)
            else:
                self._unix(seconds)
        except Exception as exc:
            self.error = str(exc)
        finally:
            self.finished.set()

    def _windows(self, seconds):
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        request = kernel.SetThreadExecutionState
        request.argtypes = [ctypes.c_uint32]
        request.restype = ctypes.c_uint32
        previous = request(0x80000001)
        if not previous:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            self.started.set()
            self.stop_event.wait(seconds)
        finally:
            if not request(0x80000000 | (previous & 0x00000003)):
                raise ctypes.WinError(ctypes.get_last_error())

    def _unix(self, seconds):
        proc = subprocess.Popen(hold_command(self.platform, seconds), start_new_session=True,
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            # Catch immediate failures, without claiming that a lid event was tested.
            self.stop_event.wait(0.35)
            if proc.poll() is not None:
                raise RuntimeError(proc.stderr.read().decode(errors='replace').strip() or 'Power request exited early.')
            self.started.set()
            while proc.poll() is None:
                if self.stop_event.wait(0.2):
                    break
            if not self.stop_event.is_set() and proc.poll() is not None:
                if proc.returncode != 0 or time.monotonic() < self.deadline - 2:
                    raise RuntimeError(proc.stderr.read().decode(errors='replace').strip() or 'Power request ended unexpectedly.')
        finally:
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    proc.wait()
            proc.stderr.close()
