"""Offline checks for the Audeze package updater."""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("updater", Path(__file__).with_name("update-packages.py"))
updater = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updater)


class AudezeUpdates(unittest.TestCase):
    def test_redirect(self):
        with patch.object(updater.subprocess, "check_output", return_value=updater.audeze_release_url("1.5.79")):
            self.assertEqual(updater.audeze_latest_version(), "1.5.79")
        with patch.object(updater.subprocess, "check_output", return_value="https://example.com/Audeze_1.5.79.pkg"):
            with self.assertRaises(ValueError):
                updater.audeze_latest_version()

    def test_signer(self):
        with patch.object(updater.subprocess, "check_output", return_value="Status: signed by a developer certificate issued by Apple for distribution\n    1. Developer ID Installer: Audeze LLC (M24FNXYA3D)\n"):
            updater.verify_audeze_installer(Path("fake.pkg"))
        with patch.object(updater.subprocess, "check_output", return_value="Status: signed by a developer certificate issued by Apple for distribution\n    1. Developer ID Installer: Example (FAKE)\n"):
            with self.assertRaises(ValueError):
                updater.verify_audeze_installer(Path("fake.pkg"))
        with patch.object(updater.subprocess, "check_output", return_value="Status: signed by an untrusted certificate\n    1. Developer ID Installer: Audeze LLC (M24FNXYA3D)\n"):
            with self.assertRaises(ValueError):
                updater.verify_audeze_installer(Path("fake.pkg"))
        with patch.object(updater.subprocess, "check_output", side_effect=subprocess.CalledProcessError(1, "pkgutil")):
            with self.assertRaises(subprocess.CalledProcessError):
                updater.verify_audeze_installer(Path("fake.pkg"))

    def test_current_and_upgrade(self):
        path = Path("Casks/audeze.rb")
        current = updater.cask_version(path.read_text())
        version = ".".join((*current.split(".")[:2], str(int(current.split(".")[2]) + 1)))
        with tempfile.TemporaryDirectory() as d:
            with patch.object(updater, "audeze_latest_version", return_value=current), patch.object(updater, "fetch") as fetch:
                updates = {}
                updater.update_audeze(Path(d), updates)
                self.assertFalse(updates)
                fetch.assert_not_called()
            def fake_fetch(url, archive):
                self.assertEqual(url, updater.audeze_release_url(version))
                archive.write_bytes(b"fake package")
            with patch.object(updater, "audeze_latest_version", return_value=version), patch.object(updater, "fetch", fake_fetch), patch.object(updater, "verify_audeze_installer") as verify:
                updates = {}
                updater.update_audeze(Path(d), updates)
                self.assertEqual(updater.cask_version(updates[path]), version)
                self.assertIn(updater.sha256(Path(d) / f"Audeze_{version}.pkg"), updates[path])
                verify.assert_called_once()
                verify.side_effect = ValueError("bad signature")
                updates = {}
                with self.assertRaises(ValueError):
                    updater.update_audeze(Path(d), updates)
                self.assertFalse(updates)


if __name__ == "__main__":
    unittest.main()
