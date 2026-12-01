import sys
import time
import unittest
from unittest.mock import patch, Mock
try:
    import tkinter as tk
    from lidreach.gui import App, select_theme, check_network
except ImportError:
    tk = None


@unittest.skipIf(tk is None, 'Tk unavailable')
class ThemeTests(unittest.TestCase):
    def test_native_preferences(self):
        themes = ('clam', 'aqua', 'vista', 'xpnative')
        self.assertEqual(select_theme('macos', themes, 'clam'), 'aqua')
        self.assertEqual(select_theme('windows', themes, 'clam'), 'vista')
        self.assertEqual(select_theme('linux', themes, 'vista'), 'clam')
        self.assertEqual(select_theme('macos', ('clam',), 'clam'), 'clam')

    @patch('lidreach.gui.shutil.which', return_value=None)
    def test_network_missing(self, which):
        self.assertEqual(check_network(), ('Tailscale not found on PATH', None))

    @patch('lidreach.gui.shutil.which', return_value='tailscale')
    @patch('lidreach.gui.subprocess.run')
    def test_invalid_ip(self, run, which):
        run.return_value = Mock(returncode=0, stdout='not an ip')
        self.assertIsNone(check_network()[1])


@unittest.skipIf(tk is None, 'Tk unavailable')
class DesktopTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'No graphical display: {exc}')
        self.app = App(self.root)
        self.root.update()

    def tearDown(self):
        if hasattr(self, 'app') and self.app.session:
            self.app.session.stop()
            self.app.session.thread.join(5)
        if hasattr(self, 'root') and self.root.winfo_exists():
            self.app.destroy()

    def wait_for(self, predicate):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            self.root.update()
            if predicate():
                return
            time.sleep(.04)
        self.fail('UI state did not update')

    @patch('lidreach.gui.messagebox.askokcancel', return_value=False)
    def test_cancel_does_not_start(self, confirm):
        self.app.action.invoke()
        self.assertIsNone(self.app.session)
        self.assertEqual(self.app.action_text.get(), 'Keep awake')

    @patch('lidreach.gui.messagebox.askokcancel', return_value=True)
    @patch('lidreach.session.Session._windows')
    @patch('lidreach.session.Session._unix')
    def test_start_stop(self, unix, windows, confirm):
        def fake(seconds):
            s = self.app.session
            # Worker may start before App assigns the session reference.
            while s is None:
                time.sleep(.01)
                s = self.app.session
            s.started.set()
            s.stop_event.wait(5)
        unix.side_effect = windows.side_effect = fake
        self.app.action.invoke()
        self.wait_for(lambda: self.app.status.get() == 'Power request active')
        self.assertEqual(str(self.app.duration_box.cget('state')), 'disabled')
        self.app.action.invoke()
        self.wait_for(lambda: self.app.session is None)
        self.assertEqual(self.app.action_text.get(), 'Keep awake')
        self.assertEqual(str(self.app.duration_box.cget('state')), 'readonly')

    @patch('lidreach.gui.check_network', return_value=('Private address', '100.64.0.1'))
    def test_connection_dialog(self, check):
        self.app.open_connection()
        self.wait_for(lambda: self.app.ip == '100.64.0.1')
        self.assertFalse(self.app.copy.instate(['disabled']))
        self.app.copy.invoke()
        self.assertEqual(self.root.clipboard_get(), '100.64.0.1')
        self.app.close_connection()
        self.assertIsNone(self.app.connection)

    @patch('lidreach.gui.messagebox.showerror')
    @patch('lidreach.gui.messagebox.askokcancel', return_value=True)
    @patch('lidreach.session.Session._windows', side_effect=RuntimeError('Denied'))
    @patch('lidreach.session.Session._unix', side_effect=RuntimeError('Denied'))
    def test_failure_restores_controls(self, unix, windows, confirm, error):
        self.app.action.invoke()
        self.wait_for(lambda: self.app.last_error == 'Denied')
        self.assertIsNone(self.app.session)
        self.assertFalse(self.app.action.instate(['disabled']))
        error.assert_called_once()
