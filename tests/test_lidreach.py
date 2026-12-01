import unittest
from unittest.mock import patch
from lidreach import cli, power


class PowerTests(unittest.TestCase):
    def test_platforms(self):
        self.assertEqual(power.backend("linux"), "linux")
        self.assertEqual(power.backend("darwin"), "macos")
        self.assertEqual(power.backend("win32"), "windows")
        with self.assertRaises(ValueError):
            power.backend("freebsd")

    def test_linux_command(self):
        args = power.hold_command("linux", 60)
        self.assertIn("--what=handle-lid-switch:sleep:idle", args)
        self.assertEqual(args[-2:], ["sleep", "60"])

    def test_macos_command(self):
        self.assertEqual(power.hold_command("darwin", 60), ["caffeinate", "-is", "-t", "60"])

    def test_bounds(self):
        for n in (0, 28801):
            with self.assertRaises(ValueError):
                power.hold(n, "linux")

    @patch("lidreach.power.subprocess.run")
    def test_hold_failure_propagates(self, run):
        run.return_value.returncode = 1
        self.assertEqual(power.hold(60, "linux"), 1)

    @patch("lidreach.power.windows_hold")
    def test_windows_dispatch(self, hold):
        self.assertEqual(power.hold(60, "win32"), 0)
        hold.assert_called_once_with(60)

    @patch("lidreach.cli.hold")
    def test_confirmed_session(self, hold):
        hold.return_value = 0
        self.assertEqual(cli.main(["hold", "--minutes", "2", "--confirm"]), 0)
        hold.assert_called_once_with(120)

    @patch("lidreach.cli.hold")
    def test_confirmation_required(self, hold):
        with self.assertRaises(SystemExit) as err:
            cli.main(["hold"])
        self.assertEqual(err.exception.code, 2)
        hold.assert_not_called()

    def test_minutes_validation(self):
        for value in ("0", "481", "bad"):
            with self.assertRaises(SystemExit):
                cli.main(["hold", "--minutes", value, "--confirm"])


if __name__ == "__main__":
    unittest.main()
