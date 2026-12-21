"""Run repository quality checks from a trusted development checkout."""

import argparse
import os
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL_DIR = ROOT / ".dev-tools" / "bin"
SHELL_NAMES = {
    "bashrc",
    ".bashrc",
    ".profile",
    "docker-jail",
    "docker-terminal-jail",
    "docker-agent-jail",
    "docker-codex-jail",
    "docker-jail-unlock",
    "docker-jail-maintenance",
}
SHELL_INTERPRETERS = {b"bash", b"sh"}


def git(root: Path, *args: str, input_data: bytes | None = None) -> bytes:
    """Read Git metadata; never interpret filenames as shell syntax."""
    return subprocess.run(
        ["git", *args],
        cwd=root,
        input=input_data,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout


def repository_files(root: Path) -> list[Path]:
    """Include tracked and nonignored new files, even before first commit."""
    raw = git(
        root,
        "ls-files",
        "-z",
        "--cached",
        "--others",
        "--exclude-standard",
    )
    files = []
    for name in sorted(set(raw.split(b"\0")) - {b""}):
        relative = Path(os.fsdecode(name))
        path = root / relative
        # Do not follow links or inspect nested repositories/submodules.
        # A removed tracked file is not part of the current working tree.
        if any(
            (root / parent).is_symlink() for parent in relative.parents
        ):
            continue
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError, NotADirectoryError:
            continue
        if stat.S_ISREG(mode):
            files.append(relative)
    return files


def text_files(root: Path, files: list[Path]) -> list[Path]:
    """Only an explicit Git -text attribute exempts file content."""
    if not files:
        return []
    names = b"".join(os.fsencode(path) + b"\0" for path in files)
    raw = git(
        root, "check-attr", "-z", "--stdin", "text", input_data=names
    )
    # Git emits NUL-delimited triples: path, attribute name, value.
    fields = raw.split(b"\0")[:-1]
    return [
        Path(os.fsdecode(name))
        for name, _, value in zip(
            fields[0::3], fields[1::3], fields[2::3], strict=True
        )
        if value != b"unset"
    ]


def whitespace_errors(data: bytes) -> list[str]:
    """Validate exact bytes instead of hiding CRLF via universal newlines."""
    errors = []
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        errors.append(
            "not valid UTF-8 (declare byte-exact data with -text)"
        )
    if b"\r" in data:
        errors.append("contains CR (use LF line endings)")
    for number, line in enumerate(data.split(b"\n"), start=1):
        if line.endswith((b" ", b"\t")):
            errors.append(f"line {number}: trailing space or tab")
    if not data.endswith(b"\n"):
        errors.append("missing final LF")
    elif data.endswith(b"\n\n"):
        errors.append("extra blank line at EOF")
    return errors


def check_whitespace(root: Path, files: list[Path]) -> bool:
    """Report every failing path without modifying any file."""
    clean = True
    paths = text_files(root, files)
    for path in paths:
        for error in whitespace_errors((root / path).read_bytes()):
            print(f"{str(path)!r}: {error}", file=sys.stderr)
            clean = False
    if clean:
        print(f"Whitespace: {len(paths)} text files passed.")
    return clean


def is_shell_file(path: Path, first_line: bytes) -> bool:
    """Recognize Bash/sh extensions, known defaults and shell shebangs."""
    if path.suffix in {".sh", ".bash"} or path.name in SHELL_NAMES:
        return True
    if not first_line.startswith(b"#!"):
        return False
    parts = first_line[2:].split()
    if not parts:
        return False
    interpreter = parts[0].rsplit(b"/", 1)[-1]
    if interpreter == b"env":
        parts = parts[1:]
        if parts and parts[0] == b"-S":
            parts = parts[1:]
        return bool(parts) and parts[0] in SHELL_INTERPRETERS
    return interpreter in SHELL_INTERPRETERS


def shell_files(root: Path, files: list[Path]) -> list[str]:
    """Return option-safe relative paths for the native shell tools."""
    shells = []
    for path in files:
        with (root / path).open("rb") as stream:
            first_line = stream.readline(4096)
        if is_shell_file(path, first_line):
            shells.append(f"./{path}")
    return shells


def run(root: Path, args: list[str]) -> bool:
    """Return failure on nonzero status or a missing external tool."""
    print(f"+ {args!r}", flush=True)
    try:
        return subprocess.run(args, cwd=root, check=False).returncode == 0
    except OSError as error:
        print(error, file=sys.stderr)
        return False


def main() -> int:
    """Run the same checks locally and in CI; no provisioning here."""
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--whitespace-only", action="store_true")
    mode.add_argument("--format-shell", action="store_true")
    args = parser.parse_args()

    try:
        files = repository_files(ROOT)
        if args.whitespace_only:
            return 0 if check_whitespace(ROOT, files) else 1

        shells = shell_files(ROOT, text_files(ROOT, files))
        shfmt = [str(TOOL_DIR / "shfmt"), "-ln", "bash", "-i", "4", "-ci"]
        if args.format_shell:
            return (
                0
                if not shells or run(ROOT, [*shfmt, "-w", *shells])
                else 1
            )

        # Evaluate all checks rather than stopping at the first failure.
        results = [check_whitespace(ROOT, files)]
        commands = [
            [sys.executable, "-m", "ruff", "check", "."],
            [sys.executable, "-m", "ruff", "format", "--check", "."],
            [sys.executable, "-m", "ty", "check"],
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-v",
            ],
        ]
        if shells:
            commands.extend(
                [
                    [
                        str(TOOL_DIR / "shellcheck"),
                        "--shell=bash",
                        *shells,
                    ],
                    [*shfmt, "-d", *shells],
                ]
            )
        else:
            print("No shell files found.")
        commands.append(
            [
                str(TOOL_DIR / "actionlint"),
                "-shellcheck",
                str(TOOL_DIR / "shellcheck"),
            ]
        )
        results.extend(run(ROOT, command) for command in commands)
        return 0 if all(results) else 1
    except (OSError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
