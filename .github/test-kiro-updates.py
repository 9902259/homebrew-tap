"""Offline checks for the Kiro package updater."""
import importlib.util
import json
import hashlib
from zipfile import ZipFile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("updater", Path(__file__).with_name("update-packages.py"))
updater = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updater)


class KiroUpdates(unittest.TestCase):
    def test_arch_checksum(self):
        recipe = Path("Casks/kiro.rb").read_text()
        new = updater.replace_arch_sha(recipe, "arm", "a" * 64)
        new = updater.replace_arch_sha(new, "intel", "b" * 64)
        self.assertIn('"' + "a" * 64 + '",', new)
        self.assertIn('"' + "b" * 64 + '"', new)
        self.assertEqual(updater.cask_version(new), updater.cask_version(recipe))

    def test_asset_requires_digest(self):
        with self.assertRaises(ValueError):
            updater.checked_asset({"assets": [{"name": "crew", "digest": "unknown"}]}, "crew")

    def test_already_current(self):
        def fake_fetch(url, path):
            version = updater.cask_version(Path("Casks/kiro.rb").read_text())
            if "metadata-dmg" in url:
                path.write_text(json.dumps({"currentRelease": version}))
            elif "manifest.json" in url:
                path.write_text(json.dumps({"version": updater.cask_version(Path("Casks/kiro-cli.rb").read_text())}))
            else:
                self.fail(f"Unexpected download: {url}")
        version = updater.cask_version(Path("Casks/kirocrew.rb").read_text())
        updates = {}
        with tempfile.TemporaryDirectory() as d, patch.object(updater, "fetch", fake_fetch), patch.object(updater, "latest_release", return_value={"tag_name": "v" + version}):
            updater.update_kiro_ide(Path(d), updates)
            updater.update_kiro_cli(Path(d), updates)
            updater.update_kiro_crew(Path(d), updates)
        self.assertEqual(updates, {})


    def test_cli_upgrade_and_checksum_rejection(self):
        current = updater.cask_version(Path("Casks/kiro-cli.rb").read_text())
        version = ".".join(map(str, (*map(int, current.split(".")[:2]), int(current.split(".")[2]) + 1)))
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            archive = d / "fixture.zip"
            with ZipFile(archive, "w") as z:
                z.writestr("kirocli/bin/kiro-cli", b"fake executable")
            payload = archive.read_bytes()
            checksum = hashlib.sha256(payload).hexdigest()
            digest = checksum

            def fake_fetch(url, path):
                if url.endswith("manifest.json"):
                    path.write_text(json.dumps({"version": version, "packages": [{"download": f"{version}/kirocli-universal-darwin.zip", "sha256": digest}]}))
                else:
                    path.write_bytes(payload)

            with patch.object(updater, "fetch", fake_fetch):
                updates = {}
                updater.update_kiro_cli(d, updates)
                recipe = updates[Path("Casks/kiro-cli.rb")]
                self.assertEqual(updater.cask_version(recipe), version)
                self.assertIn(checksum, recipe)
                digest = "0" * 64
                with self.assertRaises(ValueError):
                    updater.update_kiro_cli(d, {})


if __name__ == "__main__":
    unittest.main()
