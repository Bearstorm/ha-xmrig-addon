import importlib.util
import pathlib
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]

class ThermalTests(unittest.TestCase):
    def test_variants(self):
        for variant in ("xmrig", "xmrig_haos"):
            with self.subTest(variant=variant):
                spec = importlib.util.spec_from_file_location("guard", ROOT / variant / "rootfs/thermal_guard.py")
                guard = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(guard)
                self.assertIsNone(guard.unsafe_reason(59.9, 60))
                self.assertIsNotNone(guard.unsafe_reason(60, 60))
                self.assertIsNotNone(guard.unsafe_reason(85, 60))
                self.assertIsNotNone(guard.unsafe_reason(None, 60))
                with patch.object(guard.glob, "glob", return_value=[]), patch.object(guard.Path, "glob", return_value=[]):
                    self.assertIsNone(guard.cpu_temperature())

    def test_process_group_shutdown(self):
        import subprocess
        import sys
        for variant in ("xmrig", "xmrig_haos"):
            spec = importlib.util.spec_from_file_location("guard", ROOT / variant / "rootfs/thermal_guard.py")
            guard = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(guard)
            proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
            try:
                guard.stop_process(proc)
                self.assertIsNotNone(proc.poll())
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()

if __name__ == "__main__":
    unittest.main()
