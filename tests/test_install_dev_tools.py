"""Test native-tool provisioning failures without contacting GitHub."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

INSTALLER = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "install-dev-tools.sh"
)


class InstallerTests(unittest.TestCase):
    """Execute the real installer in a throwaway checkout with fake curl."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        script_dir = self.root / "scripts"
        script_dir.mkdir()
        self.installer = script_dir / INSTALLER.name
        shutil.copyfile(INSTALLER, self.installer)
        self.fake_bin = self.root / "fake-bin"
        self.fake_bin.mkdir()
        self.tmp = self.root / "tmp"
        self.tmp.mkdir()
        self.environment = os.environ.copy()
        self.environment["PATH"] = (
            f"{self.fake_bin}{os.pathsep}{os.defpath}"
        )
        self.environment["TMPDIR"] = str(self.tmp)
        # Make the platform branch deterministic, regardless of test host.
        self.fake_command(
            "uname",
            'case "$1" in -s) echo Linux ;; -m) echo x86_64 ;; esac\n',
        )

    def fake_command(self, name: str, body: str) -> None:
        path = self.fake_bin / name
        path.write_text("#!/bin/bash\n" + body, encoding="utf-8")
        path.chmod(0o755)

    def invoke(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(self.installer)],
            env=self.environment,
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )

    def assert_no_installation(self) -> None:
        self.assertFalse((self.root / ".dev-tools").exists())
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_download_error_aborts_and_cleans_up(self) -> None:
        self.fake_command("curl", "exit 22\n")
        result = self.invoke()
        self.assertEqual(result.returncode, 22)
        self.assert_no_installation()

    def test_digest_mismatch_aborts_before_extraction(self) -> None:
        # Supply invalid bytes where curl would save the release artifact.
        # Real sha256sum must reject them; no fake hash or tar is involved.
        self.fake_command(
            "curl",
            'while [[ "$1" != --output ]]; do shift; done\n'
            'printf "corrupted download" > "$2"\n',
        )
        result = self.invoke()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("FAILED", result.stdout)
        self.assert_no_installation()

    def test_unsupported_architecture_aborts_before_download(self) -> None:
        self.fake_command(
            "uname",
            'case "$1" in -s) echo Linux ;; -m) echo aarch64 ;; esac\n',
        )
        self.fake_command("curl", "exit 99\n")
        result = self.invoke()
        self.assertEqual(result.returncode, 1)
        self.assertIn("requires Linux x86_64", result.stderr)
        self.assert_no_installation()


if __name__ == "__main__":
    unittest.main()
