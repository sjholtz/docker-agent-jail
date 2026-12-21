"""Offline tests for the actual repository quality-checking boundary."""

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.check import (
    check_whitespace,
    is_shell_file,
    repository_files,
    run,
    shell_files,
    text_files,
    whitespace_errors,
)


class WhitespaceTests(unittest.TestCase):
    """Exercise byte-level validation, including otherwise hidden CRLF."""

    def test_valid_utf8_and_interior_blank_lines(self) -> None:
        self.assertEqual(
            whitespace_errors("café\n\n    text\n".encode()), []
        )
        self.assertEqual(whitespace_errors(b"\n"), [])

    def test_trailing_spaces_and_tabs(self) -> None:
        self.assertEqual(
            whitespace_errors(b"one \n\t\nthree\t\n"),
            [
                "line 1: trailing space or tab",
                "line 2: trailing space or tab",
                "line 3: trailing space or tab",
            ],
        )

    def test_missing_lf_including_empty_file(self) -> None:
        for data in (b"no newline", b""):
            with self.subTest(data=data):
                self.assertIn("missing final LF", whitespace_errors(data))

    def test_extra_eof_blank_lines(self) -> None:
        self.assertIn(
            "extra blank line at EOF", whitespace_errors(b"abc\n\n\n")
        )

    def test_crlf_and_standalone_cr(self) -> None:
        for data in (b"abc\r\n", b"a\rb\n"):
            with self.subTest(data=data):
                self.assertIn(
                    "contains CR (use LF line endings)",
                    whitespace_errors(data),
                )

    def test_invalid_utf8_is_not_silently_exempt(self) -> None:
        self.assertTrue(whitespace_errors(b"\xff\n"))


class RepositoryTests(unittest.TestCase):
    """Use a real temporary Git worktree, not a mocked file listing."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "-q", "--template=")
        (self.root / ".gitignore").write_text("ignored/\n")
        (self.root / ".gitattributes").write_text(
            "* text eol=lf\nfixture.bin -text\n"
        )

    def git(self, *args: str) -> None:
        subprocess.run(
            ["git", *args],
            cwd=self.root,
            check=True,
            capture_output=True,
        )

    def write(self, name: str, data: bytes) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_tracks_untracked_and_ignored_tracked_files(self) -> None:
        self.write("tracked", b"ok\n")
        self.git("add", "tracked")
        self.write("new file", b"ok\n")
        self.write("ignored/secret", b"bad")
        self.write("ignored/intentional", b"ok\n")
        self.git("add", "-f", "ignored/intentional")
        self.assertEqual(
            set(repository_files(self.root)),
            {
                Path(".gitignore"),
                Path(".gitattributes"),
                Path("tracked"),
                Path("new file"),
                Path("ignored/intentional"),
            },
        )

    def test_nul_delimiters_preserve_unusual_names(self) -> None:
        self.write("name\nwith tab\tand space", b"ok\n")
        files = repository_files(self.root)
        self.assertIn(Path("name\nwith tab\tand space"), files)
        self.assertIn(
            Path("name\nwith tab\tand space"),
            text_files(self.root, files),
        )

    def test_tracked_deletion_is_not_an_error(self) -> None:
        path = self.write("deleted", b"ok\n")
        self.git("add", "deleted")
        path.unlink()
        self.assertNotIn(Path("deleted"), repository_files(self.root))

    def test_symlinks_not_followed_including_replaced_parent(self) -> None:
        # Simulate a tracked directory replaced by a symlink. Git still
        # knows about its old file, but the checker must not read outside.
        tracked = self.write("tracked/file", b"ok\n")
        self.git("add", "tracked/file")
        tracked.unlink()
        tracked.parent.rmdir()
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / "file"
            external.write_bytes(b"outside without LF")
            (self.root / "tracked").symlink_to(outside)
            (self.root / "link").symlink_to(external)
            files = repository_files(self.root)
            self.assertNotIn(Path("tracked/file"), files)
            self.assertNotIn(Path("link"), files)

    def test_explicit_binary_exemption_and_nonmutation(self) -> None:
        fixture = self.write("fixture.bin", b"\xff\0")
        bad = self.write("bad.txt", b"bad \n\n")
        original = bad.read_bytes()
        with contextlib.redirect_stderr(io.StringIO()) as diagnostic:
            passed = check_whitespace(
                self.root, repository_files(self.root)
            )
        self.assertFalse(passed)
        self.assertIn("bad.txt", diagnostic.getvalue())
        self.assertNotIn("fixture.bin", diagnostic.getvalue())
        self.assertEqual(bad.read_bytes(), original)
        self.assertEqual(fixture.read_bytes(), b"\xff\0")
        bad.write_bytes(b"good\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(
                check_whitespace(self.root, repository_files(self.root))
            )

    def test_shell_discovery_includes_extensionless_and_hidden(
        self,
    ) -> None:
        self.write("-launcher", b"#!/usr/bin/env -S bash -e\n")
        self.write("defaults/system/bashrc", b"export FOO=bar\n")
        self.write("defaults/home/.bashrc", b"export FOO=bar\n")
        self.write("plain.sh", b"echo hello\n")
        self.write("python-tool", b"#!/usr/bin/env python3\n")
        self.write("ignored/hidden.sh", b"echo no\n")
        files = repository_files(self.root)
        self.assertEqual(
            set(shell_files(self.root, text_files(self.root, files))),
            {
                "./-launcher",
                "./defaults/system/bashrc",
                "./defaults/home/.bashrc",
                "./plain.sh",
            },
        )


class ShellAndCommandTests(unittest.TestCase):
    """Check discovery and actual subprocess failure propagation."""

    def test_direct_and_env_shebangs(self) -> None:
        for line in (
            b"#!/bin/bash\n",
            b"#! /bin/sh -e\n",
            b"#!/usr/bin/env bash\n",
            b"#!/usr/bin/env -S sh -e\n",
        ):
            with self.subTest(line=line):
                self.assertTrue(is_shell_file(Path("launch"), line))

    def test_not_shell(self) -> None:
        for line in (b"", b"#!\n", b"#!/usr/bin/env python3\n", b"bash\n"):
            with self.subTest(line=line):
                self.assertFalse(is_shell_file(Path("tool"), line))

    def test_named_shell_defaults(self) -> None:
        for name in (".profile", "docker-jail", "init.bash"):
            with self.subTest(name=name):
                self.assertTrue(is_shell_file(Path(name), b"# comment\n"))

    def test_subprocess_success_and_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(run(root, [sys.executable, "-c", "pass"]))
                self.assertFalse(
                    run(
                        root, [sys.executable, "-c", "raise SystemExit(7)"]
                    )
                )

    def test_missing_tool_fails(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()) as diagnostic,
            ):
                self.assertFalse(run(root, [str(root / "absent-tool")]))
            self.assertIn("absent-tool", diagnostic.getvalue())


if __name__ == "__main__":
    unittest.main()
