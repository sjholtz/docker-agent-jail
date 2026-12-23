"""Trusted host initialization and image build helpers (Phase 2)."""

import argparse
import base64
import binascii
import os
import platform
import re
import shutil
import ssl
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = "docker-agent-jail"
DEFAULT_TAG = "docker-agent-jail:dev"
UBUNTU_VERSION = "26.04"
UV_VERSION = "0.13.15"
CODEX_VERSION = "0.179.0"
CODEX_SHA256 = (
    "415bdd1152999b6d54c36986fb8f0b6fcf0ed6dfd1fdeab6f3137273cf1eb3cf"
)
CONTEXT_FILES = (
    "Dockerfile",
    ".dockerignore",
    "defaults/system/bashrc",
    "defaults/home/.bashrc",
    "defaults/home/.profile",
    "defaults/home/.gitconfig",
)
CA_NAME = "mitmproxy.crt"
MAX_CERT_BYTES = 128 * 1024


class SetupError(Exception):
    """An expected setup failure with a human-readable diagnostic."""


def check_host() -> None:
    """Check prerequisites without installing packages or granting access."""
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise SetupError("Phase 2 targets Linux x86_64.")
    if sys.version_info[:2] != (3, 14):
        raise SetupError("Python 3.14 is required on the host.")
    for tool in ("docker", "openssl"):
        if shutil.which(tool) is None:
            raise SetupError(f"Required command not found: {tool}")

    # A client executable alone is not proof of usable daemon access.
    result = subprocess.run(
        ["docker", "info", "--format", "{{.OSType}} {{.Architecture}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise SetupError(
            "Docker daemon unavailable or access denied. "
            "Check your trusted Docker context and permissions. "
            + result.stderr.strip()
        )
    if result.stdout.strip() not in {"linux x86_64", "linux amd64"}:
        raise SetupError("The selected Docker daemon must be Linux amd64.")


def xdg_path(variable: str, fallback: Path) -> Path:
    """Use the XDG default for an unset/empty value; reject relative paths."""
    value = os.environ.get(variable)
    base = Path(value) if value else fallback
    if not base.is_absolute():
        raise SetupError(f"{variable} must be an absolute path.")
    return base / APP_DIR


def private_directory(path: Path) -> None:
    """Create an owned private leaf, without altering pre-existing modes."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        pass

    # lstat rejects a symlink even if its target is a private directory.
    info = path.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.geteuid()
        or info.st_mode & 0o077
        or info.st_mode & 0o700 != 0o700
    ):
        raise SetupError(
            f"Refusing {path}: expected an owned private directory "
            "(owner rwx, no group/other permissions, not a symlink)."
        )


def initialize() -> None:
    """Prepare only trusted host directories; leave existing files alone."""
    check_host()
    home = Path.home()
    config = xdg_path("XDG_CONFIG_HOME", home / ".config")
    state = xdg_path("XDG_STATE_HOME", home / ".local" / "state")
    for path in (config, state):
        private_directory(path)
        print(f"Ready: {path}")


def read_regular(path: Path, limit: int | None = None) -> bytes:
    """Read regular file bytes without following the final symlink."""
    # O_NONBLOCK avoids hanging on an unexpected FIFO before fstat.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise SetupError(f"Not a regular file: {path}")
        data = stream.read() if limit is None else stream.read(limit + 1)
    if limit is not None and len(data) > limit:
        raise SetupError(f"File exceeds permitted size: {path}")
    return data


def openssl(args: list[str], data: bytes | None = None) -> bytes:
    """Run an OpenSSL validation step without echoing certificate contents."""
    result = subprocess.run(
        ["openssl", *args], input=data, capture_output=True, check=False
    )
    if result.returncode:
        raise SetupError(
            f"Certificate validation failed: openssl {args[0]}"
        )
    return result.stdout


def stage_certificate(source: Path, destination: Path) -> None:
    """Accept one public, currently valid, self-signed CA certificate."""
    try:
        data = read_regular(source, MAX_CERT_BYTES)
    except FileNotFoundError as error:
        raise SetupError(
            f"Public CA not found: {source}. Use --without-ca explicitly "
            "for a certificate-free image."
        ) from error
    match = re.fullmatch(
        rb"-----BEGIN CERTIFICATE-----\r?\n"
        rb"([A-Za-z0-9+/=\r\n]+)\r?\n"
        rb"-----END CERTIFICATE-----\r?\n?",
        data,
    )
    if match is None:
        raise SetupError(
            "Expected exactly one PEM CERTIFICATE block; "
            "private keys, bundles and extra data are forbidden."
        )
    try:
        der = base64.b64decode(
            b"".join(match[1].splitlines()), validate=True
        )
    except binascii.Error as error:
        raise SetupError("Invalid certificate base64.") from error

    # OpenSSL may parse the first DER object and ignore appended bytes.
    # Re-encode and compare before allowing any bytes into the build.
    canonical = openssl(["x509", "-inform", "DER", "-outform", "DER"], der)
    if der != canonical:
        raise SetupError(
            "Certificate contains extra or noncanonical data."
        )
    constraints = openssl(
        ["x509", "-inform", "DER", "-noout", "-ext", "basicConstraints"],
        canonical,
    )
    if b"CA:TRUE" not in constraints:
        raise SetupError(
            "Certificate must have CA:TRUE basic constraints."
        )

    # Use only canonical public certificate bytes, not the source file.
    destination.write_text(
        ssl.DER_cert_to_PEM_cert(canonical), encoding="ascii"
    )
    # Treat this exact CA as the only trust anchor, and check its own
    # signature and validity. No ambient system trust is consulted.
    openssl(
        [
            "verify",
            "-check_ss_sig",
            "-no-CApath",
            "-no-CAstore",
            "-CAfile",
            str(destination),
            str(destination),
        ]
    )


def stage_context(context: Path, certificate: Path | None) -> None:
    """Populate a private context using only the explicit source list."""
    context.mkdir(mode=0o700)
    for name in CONTEXT_FILES:
        target = context / name
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        target.write_bytes(read_regular(ROOT / name))
    cert_dir = context / "certificates"
    cert_dir.mkdir(mode=0o700)
    (cert_dir / ".keep").touch()
    if certificate is not None:
        stage_certificate(certificate, cert_dir / CA_NAME)


def validate_versions(args: argparse.Namespace) -> str:
    """Accept release versions and require a matching reviewed Codex hash."""
    if re.fullmatch(r"[0-9]{2}\.[0-9]{2}", args.ubuntu_version) is None:
        raise SetupError("Ubuntu version must be a release such as 26.04.")
    for version in (args.uv_version, args.codex_version):
        if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) is None:
            raise SetupError(
                "Tool versions must be exact numeric releases."
            )
    digest = args.codex_sha256
    if args.codex_version == CODEX_VERSION:
        if digest is not None and digest != CODEX_SHA256:
            raise SetupError(
                "Default Codex release requires its pinned hash."
            )
        return CODEX_SHA256
    if digest is None or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
        raise SetupError(
            "A changed Codex release requires --codex-sha256."
        )
    return digest


def build(args: argparse.Namespace) -> None:
    """Build only the explicitly staged context and report the image ID."""
    digest = validate_versions(args)
    check_host()
    certificate = None
    if not args.without_ca:
        certificate = (
            args.ca_cert
            if args.ca_cert is not None
            else Path.home() / ".mitmproxy" / "mitmproxy-ca-cert.pem"
        )

    # The ID file is outside the context. Cleanup covers only this unique
    # private staging directory, including failed builds and Ctrl-C.
    with tempfile.TemporaryDirectory(prefix="docker-agent-build-") as tmp:
        staging = Path(tmp)
        context = staging / "context"
        iidfile = staging / "image-id"
        stage_context(context, certificate)
        command = [
            "docker",
            "build",
            "--pull",
            "--load",
            "--platform=linux/amd64",
            f"--tag={args.tag}",
            f"--iidfile={iidfile}",
            f"--build-arg=UBUNTU_VERSION={args.ubuntu_version}",
            f"--build-arg=UV_VERSION={args.uv_version}",
            f"--build-arg=CODEX_VERSION={args.codex_version}",
            f"--build-arg=CODEX_SHA256={digest}",
            str(context),
        ]
        subprocess.run(command, check=True)
        image_id = iidfile.read_text(encoding="ascii").strip()
        if re.fullmatch(r"sha256:[0-9a-f]{64}", image_id) is None:
            raise SetupError("Docker returned an invalid image ID.")
        inspected = subprocess.run(
            [
                "docker",
                "image",
                "inspect",
                "--format",
                "{{.Id}}",
                "--",
                args.tag,
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        if re.fullmatch(r"sha256:[0-9a-f]{64}", inspected) is None:
            raise SetupError("Docker returned an invalid local image ID.")
        # BuildKit's result digest can differ from a local image ID.
        print(f"Build result: {image_id}")
        print(f"Built {args.tag}: {inspected}")


def main() -> int:
    """Parse host commands and report expected failures without tracebacks."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "initialize", help="Check host and prepare XDG dirs"
    )
    image = commands.add_parser(
        "build", help="Build the development image"
    )
    image.add_argument("--tag", default=DEFAULT_TAG)
    image.add_argument("--ubuntu-version", default=UBUNTU_VERSION)
    image.add_argument("--uv-version", default=UV_VERSION)
    image.add_argument("--codex-version", default=CODEX_VERSION)
    image.add_argument("--codex-sha256")
    ca = image.add_mutually_exclusive_group()
    ca.add_argument("--ca-cert", type=Path)
    ca.add_argument("--without-ca", action="store_true")
    args = parser.parse_args()

    # Restrict newly created host state and temporary files, not existing
    # user directories or credentials. This applies only to this process.
    os.umask(0o077)
    try:
        if args.command == "initialize":
            initialize()
        else:
            build(args)
    except (SetupError, OSError, subprocess.CalledProcessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
