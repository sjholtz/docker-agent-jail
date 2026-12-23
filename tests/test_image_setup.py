"""Exercise the actual Phase 2 host entry points without a Docker daemon."""

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import TypedDict

from scripts.image_setup import (
    CODEX_SHA256,
    CODEX_VERSION,
    CONTEXT_FILES,
    UBUNTU_VERSION,
    UV_VERSION,
)

ROOT = Path(__file__).resolve().parents[1]
IMAGE_ID = "sha256:" + "a" * 64

# The stand-in records the full command and staged bytes before returning
# a synthetic image ID. The real host implementation handles every
# filesystem and certificate operation itself.
FAKE_DOCKER = """#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path

args = sys.argv[1:]
if args[0] == "info":
    if os.getenv("FAKE_DOCKER_DENIED"):
        print("permission denied", file=sys.stderr)
        sys.exit(1)
    print(os.getenv("FAKE_DOCKER_PLATFORM", "linux x86_64"))
elif args[0] == "build":
    context = Path(args[-1])
    record = {
        "args": args,
        "context": str(context),
        "files": {
            str(p.relative_to(context)): p.read_bytes().hex()
            for p in context.rglob("*") if p.is_file()
        },
    }
    Path(os.environ["FAKE_DOCKER_LOG"]).write_text(json.dumps(record))
    if os.getenv("FAKE_DOCKER_BUILD_FAIL"):
        sys.exit(42)
    iidfile = next(a.split("=", 1)[1] for a in args
                   if a.startswith("--iidfile="))
    Path(iidfile).write_text("sha256:" + "a" * 64 + "\\n")
elif args[:2] == ["image", "inspect"]:
    print("sha256:" + "a" * 64)
else:
    sys.exit("Unexpected Docker invocation")
"""


class BuildRecord(TypedDict):
    """Synthetic Docker observation of a build invocation."""

    args: list[str]
    context: str
    files: dict[str, str]


class ImageSetupTests(unittest.TestCase):
    """Isolate HOME, XDG paths, staging and Docker for each test."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.test_root = Path(temporary.name)
        self.home = self.test_root / "host home"
        self.home.mkdir()
        self.cwd = self.test_root / "other project"
        self.cwd.mkdir()
        self.bin = self.test_root / "bin"
        self.bin.mkdir()
        docker = self.bin / "docker"
        docker.write_text(FAKE_DOCKER)
        docker.chmod(0o755)
        self.log = self.test_root / "docker.json"
        self.tmp = self.test_root / "staging"
        self.tmp.mkdir()
        self.env = os.environ.copy()
        for name in ("XDG_CONFIG_HOME", "XDG_STATE_HOME"):
            self.env.pop(name, None)
        self.env.update(
            HOME=str(self.home),
            TMPDIR=str(self.tmp),
            PATH=os.pathsep.join(
                (
                    str(self.bin),
                    str(Path(sys.executable).parent),
                    os.defpath,
                )
            ),
            FAKE_DOCKER_LOG=str(self.log),
        )

    def run_script(
        self, name: str, *args: str
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(ROOT / name), *args],
            env=self.env,
            cwd=self.cwd,
            text=True,
            capture_output=True,
            check=False,
        )

    def read_build(self) -> BuildRecord:
        # This is the controlled fixture's JSON, not arbitrary external data.
        record: BuildRecord = json.loads(self.log.read_text())
        return record

    def make_certificate(self, ca: bool = True) -> tuple[Path, Path]:
        cert_dir = self.home / ".mitmproxy"
        cert_dir.mkdir(exist_ok=True)
        cert = cert_dir / "mitmproxy-ca-cert.pem"
        key = cert_dir / "mitmproxy-ca.pem"
        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "ec",
                "-pkeyopt",
                "ec_paramgen_curve:P-256",
                "-noenc",
                "-days",
                "2",
                "-subj",
                "/CN=Phase 2 synthetic certificate",
                "-addext",
                f"basicConstraints=critical,CA:{'TRUE' if ca else 'FALSE'}",
                "-keyout",
                str(key),
                "-out",
                str(cert),
            ],
            check=True,
            capture_output=True,
        )
        return cert, key

    def assert_clean_stage(self) -> None:
        self.assertEqual(list(self.tmp.iterdir()), [])

    def assert_failed_without_build(
        self, result: subprocess.CompletedProcess[str], fragment: str
    ) -> None:
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(fragment, result.stderr)
        self.assertFalse(self.log.exists())
        self.assert_clean_stage()

    def test_initialize_defaults_and_repeat_preserves_files(self) -> None:
        config = self.home / ".config/docker-agent-jail"
        state = self.home / ".local/state/docker-agent-jail"
        self.assertEqual(self.run_script("initialize.sh").returncode, 0)
        for path in (config, state):
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700)
        credentials = config / "credentials.env"
        credentials.write_text("synthetic example\n")
        credentials.chmod(0o600)
        config_file = config / "config.toml"
        config_file.write_text("# pre-existing configuration\n")
        self.assertEqual(self.run_script("initialize.sh").returncode, 0)
        self.assertEqual(credentials.read_text(), "synthetic example\n")
        self.assertEqual(stat.S_IMODE(credentials.stat().st_mode), 0o600)
        self.assertEqual(
            config_file.read_text(), "# pre-existing configuration\n"
        )
        self.assertFalse(self.log.exists())

    def test_initialize_xdg_override_and_empty_defaults(self) -> None:
        self.env["XDG_CONFIG_HOME"] = str(self.test_root / "config dir")
        self.env["XDG_STATE_HOME"] = ""
        self.assertEqual(self.run_script("initialize.sh").returncode, 0)
        self.assertTrue(
            (self.test_root / "config dir/docker-agent-jail").is_dir()
        )
        self.assertTrue(
            (self.home / ".local/state/docker-agent-jail").is_dir()
        )
        self.assertFalse((self.home / ".config").exists())

    def test_relative_xdg_is_rejected(self) -> None:
        self.env["XDG_CONFIG_HOME"] = "relative"
        result = self.run_script("initialize.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("absolute path", result.stderr)
        self.assertFalse((self.cwd / "relative").exists())

    def test_symlink_or_public_config_leaf_is_rejected(self) -> None:
        config = self.home / ".config/docker-agent-jail"
        config.parent.mkdir()
        target = self.test_root / "outside"
        target.mkdir(mode=0o700)
        sentinel = target / "keep"
        sentinel.write_text("untouched\n")
        config.symlink_to(target)
        result = self.run_script("initialize.sh")
        self.assertIn("not a symlink", result.stderr)
        self.assertNotEqual(result.returncode, 0)
        config.unlink()
        config.mkdir(mode=0o755)
        result = self.run_script("initialize.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(stat.S_IMODE(config.stat().st_mode), 0o755)
        config.chmod(0o500)
        result = self.run_script("initialize.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(stat.S_IMODE(config.stat().st_mode), 0o500)
        config.chmod(0o700)
        self.assertEqual(sentinel.read_text(), "untouched\n")

    def test_unavailable_docker_creates_no_state(self) -> None:
        self.env["FAKE_DOCKER_DENIED"] = "1"
        result = self.run_script("initialize.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("access denied", result.stderr)
        self.assertFalse((self.home / ".config").exists())
        self.assertFalse((self.home / ".local").exists())

    def test_missing_docker_and_incompatible_daemon(self) -> None:
        self.env["FAKE_DOCKER_PLATFORM"] = "linux aarch64"
        self.assert_failed_without_build(
            self.run_script("build.sh", "--without-ca"), "Linux amd64"
        )
        (self.bin / "docker").unlink()
        # Debian test host has no docker; restrict PATH to controlled tools
        # so the test behaves identically even on a real Docker host.
        self.env["PATH"] = os.pathsep.join(
            (str(self.bin), str(Path(sys.executable).parent))
        )
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/image_setup.py"),
                "initialize",
            ],
            env=self.env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertIn("Required command not found: docker", result.stderr)
        self.assertNotEqual(result.returncode, 0)

    def test_default_ca_and_exact_context_allowlist(self) -> None:
        cert, key = self.make_certificate()
        (self.cwd / ".env").write_text("synthetic never stage\n")
        (self.home / ".bash_history").write_text("synthetic history\n")
        result = self.run_script("build.sh")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(IMAGE_ID, result.stdout)
        record = self.read_build()
        self.assertEqual(
            set(record["files"]),
            {
                *CONTEXT_FILES,
                "certificates/.keep",
                "certificates/mitmproxy.crt",
            },
        )
        staged = bytes.fromhex(
            record["files"]["certificates/mitmproxy.crt"]
        )
        self.assertEqual(staged, cert.read_bytes())
        self.assertNotIn(key.read_bytes(), staged)
        for name in CONTEXT_FILES:
            self.assertEqual(
                bytes.fromhex(record["files"][name]),
                (ROOT / name).read_bytes(),
            )
        self.assert_clean_stage()

    def test_explicit_certificate_free_build_and_rebuild(self) -> None:
        self.make_certificate()
        for _ in range(2):
            result = self.run_script(
                "build.sh", "--without-ca", "--tag", "test-image:one"
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            record = self.read_build()
            self.assertEqual(
                set(record["files"]),
                {*CONTEXT_FILES, "certificates/.keep"},
            )
            self.assertIn("--tag=test-image:one", record["args"])
            self.assertIn("--platform=linux/amd64", record["args"])
            self.assertIn("--load", record["args"])
            self.assert_clean_stage()

    def test_explicit_certificate_path_with_spaces(self) -> None:
        cert, _ = self.make_certificate()
        other = self.cwd / "public cert.pem"
        cert.rename(other)
        result = self.run_script("build.sh", "--ca-cert", str(other))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "certificates/mitmproxy.crt", self.read_build()["files"]
        )
        self.assert_clean_stage()

    def test_default_failure_when_ca_missing(self) -> None:
        self.assert_failed_without_build(
            self.run_script("build.sh"), "--without-ca"
        )

    def test_reject_private_key_or_appended_key_or_bundle(self) -> None:
        cert, key = self.make_certificate()
        for data in (
            key.read_bytes(),
            cert.read_bytes() + key.read_bytes(),
            cert.read_bytes() * 2,
        ):
            with self.subTest(size=len(data)):
                invalid = self.cwd / "invalid.pem"
                invalid.write_bytes(data)
                self.assert_failed_without_build(
                    self.run_script("build.sh", "--ca-cert", str(invalid)),
                    "exactly one",
                )

    def test_reject_non_ca_malformed_and_symlink(self) -> None:
        cert, _ = self.make_certificate(ca=False)
        self.assert_failed_without_build(
            self.run_script("build.sh"), "CA:TRUE"
        )
        cert.write_text("not a certificate\n")
        self.assert_failed_without_build(
            self.run_script("build.sh"), "exactly one"
        )
        link = self.cwd / "link.pem"
        link.symlink_to(cert)
        self.assert_failed_without_build(
            self.run_script("build.sh", "--ca-cert", str(link)), "Error:"
        )

    def test_reject_der_trailing_bytes(self) -> None:
        import base64
        import ssl

        cert, _ = self.make_certificate()
        der = ssl.PEM_cert_to_DER_cert(cert.read_text())
        payload = base64.encodebytes(der + b"synthetic extra data")
        cert.write_bytes(
            b"-----BEGIN CERTIFICATE-----\n"
            + payload
            + b"-----END CERTIFICATE-----\n"
        )
        self.assert_failed_without_build(
            self.run_script("build.sh"), "extra or noncanonical"
        )

    def test_build_args_pinned_validated_and_forwarded(self) -> None:
        result = self.run_script("build.sh", "--without-ca")
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.read_build()["args"]
        for key, value in (
            ("UBUNTU_VERSION", UBUNTU_VERSION),
            ("UV_VERSION", UV_VERSION),
            ("CODEX_VERSION", CODEX_VERSION),
            ("CODEX_SHA256", CODEX_SHA256),
        ):
            self.assertIn(f"--build-arg={key}={value}", args)
        self.log.unlink()
        self.assert_failed_without_build(
            self.run_script(
                "build.sh", "--without-ca", "--codex-version", "1.2.3"
            ),
            "--codex-sha256",
        )
        self.assert_failed_without_build(
            self.run_script(
                "build.sh",
                "--without-ca",
                "--uv-version",
                "0.1.2;touch injected",
            ),
            "exact numeric",
        )
        result = self.run_script(
            "build.sh",
            "--without-ca",
            "--ubuntu-version",
            "26.10",
            "--uv-version",
            "1.2.3",
            "--codex-version",
            "2.3.4",
            "--codex-sha256",
            "b" * 64,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.read_build()["args"]
        for key, value in (
            ("UBUNTU_VERSION", "26.10"),
            ("UV_VERSION", "1.2.3"),
            ("CODEX_VERSION", "2.3.4"),
            ("CODEX_SHA256", "b" * 64),
        ):
            self.assertIn(f"--build-arg={key}={value}", args)

    def test_build_failure_cleans_context(self) -> None:
        self.env["FAKE_DOCKER_BUILD_FAIL"] = "1"
        result = self.run_script("build.sh", "--without-ca")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(Path(self.read_build()["context"]).exists())
        self.assertNotIn("Built ", result.stdout)
        self.assert_clean_stage()

    def test_dockerfile_default_pins_match_host(self) -> None:
        dockerfile = (ROOT / "Dockerfile").read_text()
        for name, value in (
            ("UBUNTU_VERSION", UBUNTU_VERSION),
            ("UV_VERSION", UV_VERSION),
            ("CODEX_VERSION", CODEX_VERSION),
            ("CODEX_SHA256", CODEX_SHA256),
        ):
            self.assertIn(f"ARG {name}={value}\n", dockerfile)


class BashDefaultsTests(unittest.TestCase):
    """Execute the actual system defaults in an isolated interactive Bash."""

    def test_interactive_settings_and_prompt_hook_preservation(
        self,
    ) -> None:
        source = ROOT / "defaults/system/bashrc"
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = {"HOME": str(home), "PATH": os.defpath, "TERM": "dumb"}
            script = """
PROMPT_COMMAND='echo existing'
source "$1"
source "$1"
[[ "$EDITOR" == nano && "$VISUAL" == nano ]]
[[ "$HISTSIZE" == -1 && "$HISTFILESIZE" == -1 ]]
[[ "$HISTCONTROL" == ignorespace ]]
shopt -q histappend
[[ "${PROMPT_COMMAND[0]}" == 'history -a' ]]
[[ "${PROMPT_COMMAND[1]}" == 'echo existing' ]]
[[ "${#PROMPT_COMMAND[@]}" == 2 ]]
[[ "$PATH" == "$HOME/.local/bin:$2" ]]
"""
            result = subprocess.run(
                [
                    "bash",
                    "--noprofile",
                    "--norc",
                    "-eic",
                    script,
                    "bash",
                    str(source),
                    os.defpath,
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_prompt_appends_and_leading_space_is_excluded(self) -> None:
        source = ROOT / "defaults/system/bashrc"
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = {
                "HOME": str(home),
                "PATH": os.defpath,
                "TERM": "dumb",
                "SOURCE": str(source),
            }
            script = (
                ' source "$SOURCE"\n'
                "echo visible_history_probe\n"
                " echo private_history_probe\n"
                ' grep -Fxq "echo visible_history_probe" "$HISTFILE" && touch "$HOME/prompt-appended"\n'
                "exit\n"
            )
            result = subprocess.run(
                ["bash", "--noprofile", "--norc", "-i"],
                input=script,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((home / "prompt-appended").is_file())
            history = (home / ".bash_history").read_text().splitlines()
            self.assertIn("echo visible_history_probe", history)
            self.assertNotIn(" echo private_history_probe", history)
            self.assertNotIn("echo private_history_probe", history)


class DockerfileVersionCheckTests(unittest.TestCase):
    """Exercise the actual final RUN shell recipe without a Docker daemon."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name) / "home"
        self.home.mkdir()
        commands = self.home.parent / "bin"
        commands.mkdir()
        # The fake Codex behaves like --version in the reported image:
        # helper files are created before exiting, even on a failed run.
        binaries = {
            "uv": f"printf 'uv {UV_VERSION} (test)\\n'\n",
            "uvx": "printf 'uvx test\\n'\n",
            "codex": """set -eu
case "$CODEX_HOME" in
    "$HOME"/.codex-build-check.*) ;;
    *) exit 1 ;;
esac
test -d "$CODEX_HOME"
mkdir -p "$CODEX_HOME/tmp/arg0-linux/codex-arg0-test"
touch "$CODEX_HOME/tmp/arg0-linux/codex-arg0-test/.lock"
printf '%s\\n' "${FAKE_CODEX_VERSION}"
exit "${FAKE_CODEX_STATUS}"
""",
        }
        for name, body in binaries.items():
            path = commands / name
            path.write_text("#!/bin/sh\n" + body)
            path.chmod(0o755)
        self.env = {
            "HOME": str(self.home),
            "PATH": os.pathsep.join(
                (
                    str(commands),
                    str(Path(sys.executable).parent),
                    os.defpath,
                )
            ),
            "UV_VERSION": UV_VERSION,
            "CODEX_VERSION": CODEX_VERSION,
            "FAKE_CODEX_VERSION": f"codex-cli {CODEX_VERSION}",
            "FAKE_CODEX_STATUS": "0",
        }
        # Execute the final RUN instruction verbatim in a POSIX shell,
        # the same shell dialect Docker uses for this recipe.
        recipe = (ROOT / "Dockerfile").read_text()
        self.command = recipe.rsplit("\nRUN ", 1)[1].split("\n\nCMD ", 1)[
            0
        ]

    def run_version_check(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["/bin/sh", "-c", self.command],
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_version_check_leaves_clean_home(self) -> None:
        result = self.run_version_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_wrong_version_cleans_temporary_home(self) -> None:
        self.env["FAKE_CODEX_VERSION"] = "codex-cli 0.0.0"
        result = self.run_version_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_nonzero_version_command_cleans_temporary_home(self) -> None:
        self.env["FAKE_CODEX_STATUS"] = "42"
        result = self.run_version_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_existing_codex_state_fails_without_deleting_it(self) -> None:
        codex_home = self.home / ".codex"
        codex_home.mkdir()
        sentinel = codex_home / "keep"
        sentinel.write_text("synthetic state\n")
        result = self.run_version_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(sentinel.read_text(), "synthetic state\n")
        self.assertEqual(list(self.home.iterdir()), [codex_home])
