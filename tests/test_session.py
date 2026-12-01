import os
import sys
import unittest
from unittest.mock import patch
from lidreach.session import Session


class SessionTests(unittest.TestCase):
    def test_invalid_duration(self):
        for n in [0, 481, '60']:
            with self.assertRaises(ValueError):
                Session().start(n)

    def test_backend_error_reported(self):
        s=Session('unsupported'); s.start(1)
        self.assertTrue(s.finished.wait(3)); self.assertIsNotNone(s.error)

    @unittest.skipIf(os.name == 'nt', 'POSIX process group test')
    def test_stop_releases_process(self):
        with patch('lidreach.session.hold_command', return_value=[sys.executable, '-c', 'import time; time.sleep(60)']):
            s=Session('linux'); s.start(1)
            try:
                self.assertTrue(s.started.wait(3)); self.assertIsNone(s.error)
                s.stop(); self.assertTrue(s.finished.wait(4)); self.assertIsNone(s.error)
            finally:
                s.stop(); s.thread.join(5)

    @unittest.skipIf(os.name == 'nt', 'POSIX backend test')
    def test_immediate_failure(self):
        with patch('lidreach.session.hold_command', return_value=[sys.executable,'-c','import sys; sys.stderr.write("denied"); sys.exit(1)']):
            s=Session('linux'); s.start(1)
            self.assertTrue(s.finished.wait(10)); self.assertIn('denied',s.error)

    @unittest.skipIf(os.name == 'nt', 'POSIX backend test')
    def test_unexpected_clean_exit(self):
        with patch('lidreach.session.hold_command', return_value=[sys.executable, '-c', 'import time; time.sleep(.65)']):
            s = Session('linux'); s.start(1)
            self.assertTrue(s.finished.wait(5)); self.assertIn('unexpectedly', s.error)

if __name__=='__main__': unittest.main()
