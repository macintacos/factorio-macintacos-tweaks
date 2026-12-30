"""Tests of the tasks in .mise/tasks/, on scratch folders. Factorio isn't needed."""

import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from typing import Final
from unittest import mock
from zipfile import ZipFile

ROOT: Final = Path(__file__).resolve().parents[1]
TASKS: Final = ROOT / ".mise" / "tasks"

DASHES: Final = "-" * 99
CHANGELOG: Final = f"""{DASHES}
Version: 0.2.0
Date: 2026-12-30
  Changes:
    - One entry.
    - Another entry,
      on two lines.
  Bugfixes:
    - One entry.
{DASHES}
Version: 0.1.0
  Features:
    - One entry.
"""


def load_build() -> ModuleType:
    """Import the build task, which has no .py at the end of its name."""
    sys.dont_write_bytecode = True
    loader = SourceFileLoader("build", str(TASKS / "build"))
    spec = importlib.util.spec_from_loader("build", loader)
    assert spec
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class Changelog(unittest.TestCase):
    """What the build says about a changelog."""

    def test_accepts_what_the_game_reads(self) -> None:
        """Dates and categories are optional, and an entry may say anything."""
        build = load_build()
        for text in (
            CHANGELOG,
            CHANGELOG.replace("\nVersion: 0.1.0", "\nVersion: 0.1.0\n"),
            CHANGELOG.replace("One entry.", "Needs Version: 3 of it."),
        ):
            with self.subTest(text=text):
                self.assertEqual(list(build.changelog_problems(text)), [])

    def test_names_the_line_the_game_would_refuse(self) -> None:
        """Each rule of changelog-format.html, broken once."""
        build = load_build()
        entry = "    - One entry."
        for what, line, text in (
            ("98 dashes", 1, CHANGELOG.replace(DASHES, DASHES[1:], 1)),
            ("100 dashes", 10, f"-{DASHES}".join(CHANGELOG.rsplit(DASHES, 1))),
            ("empty line below", 2, CHANGELOG.replace("\nVersion", "\n\nVersion", 1)),
            ("no dashes", 10, "".join(CHANGELOG.rsplit(f"{DASHES}\n", 1))),
            ("tab", 5, CHANGELOG.replace(entry, "\t- One entry.", 1)),
            ("trailing space", 5, CHANGELOG.replace(entry, f"{entry} ", 1)),
            ("Windows line end", 5, CHANGELOG.replace(entry, f"{entry}\r", 1)),
            ("3 spaces", 5, CHANGELOG.replace(entry, entry[1:], 1)),
            ("5 spaces", 7, CHANGELOG.replace("      on", "     on")),
            ("no colon", 4, CHANGELOG.replace("Changes:", "Changes")),
            ("no category", 4, CHANGELOG.replace("  Changes:\n", "")),
            ("no space", 2, CHANGELOG.replace("Version: ", "Version:", 1)),
            ("two numbers", 11, CHANGELOG.replace("0.1.0", "0.1")),
            ("version 0.0.0", 11, CHANGELOG.replace("0.1.0", "0.0.0")),
            ("large number", 11, CHANGELOG.replace("0.1.0", "0.1.65536")),
            ("same version", 11, CHANGELOG.replace("0.1.0", "0.2.0")),
            ("two dates", 4, CHANGELOG.replace("Date", "Date: today\nDate")),
            ("same entry", 6, CHANGELOG.replace(entry, f"{entry}\n{entry}", 1)),
            ("text on top", 1, f"Changes\n{CHANGELOG}"),
            ("no version", 1, ""),
        ):
            with self.subTest(what):
                problems = list(build.changelog_problems(text))
                self.assertIn(line, [number for number, _ in problems])


def write_mod(root: Path) -> Path:
    """Make the smallest mod that the build takes."""
    mod = root / "mods" / "mac-core"
    mod.mkdir(parents=True)
    (mod / "info.json").write_text(json.dumps({"name": mod.name, "version": "0.2.0"}))
    (mod / "changelog.txt").write_text(CHANGELOG)
    (root / "dist").mkdir()
    return mod


class Build(unittest.TestCase):
    """What the build puts into dist/."""

    def test_leaves_hidden_files_out(self) -> None:
        """Finder, editors and network drives leave some next to the code."""
        with TemporaryDirectory() as folder:
            mod = write_mod(Path(folder))
            for name in (".DS_Store", "._color.lua", ".color.lua.swp", "color.lua"):
                (mod / name).touch()
            target = load_build().pack(mod, Path(folder, "dist"))
            with ZipFile(target) as archive:
                self.assertEqual(
                    archive.namelist(),
                    [
                        "mac-core/changelog.txt",
                        "mac-core/color.lua",
                        "mac-core/info.json",
                    ],
                )

    def test_leaves_nothing_behind_when_it_fails(self) -> None:
        """An unfinished zip has a name of its own, so nothing would clear it."""
        with TemporaryDirectory() as folder:
            mod, dist = write_mod(Path(folder)), Path(folder, "dist")
            with (
                mock.patch.object(ZipFile, "write", side_effect=OSError("disk full")),
                self.assertRaises(OSError),
            ):
                load_build().pack(mod, dist)
            self.assertEqual(list(dist.iterdir()), [])

    def test_clears_old_zips_beside_another_build(self) -> None:
        """The other build may delete one between the search and the deletion."""
        with TemporaryDirectory() as folder:
            dist = Path(folder)
            old, new = dist / "mac-core_0.1.0.zip", dist / "mac-core_0.2.0.zip"
            new.touch()
            with mock.patch.object(Path, "glob", return_value=[old, new]):
                load_build().clear_old(dist, [new])
            self.assertEqual(list(dist.iterdir()), [new])


def copy_task(name: str, root: Path) -> None:
    """Put a task and what it reads into a folder, where it can't touch the real one."""
    shutil.copytree(ROOT / "scripts", root / "scripts")
    shutil.copy(TASKS / name, root / name)


def write_command(folder: Path, name: str, script: str) -> None:
    """Put a shell script in front of a program that a task calls."""
    folder.mkdir(exist_ok=True)
    (folder / name).write_text(f"#!/bin/sh\n{script}\n")
    (folder / name).chmod(0o755)


class Install(unittest.TestCase):
    """What the install does to the mods folder."""

    def install(self, root: Path) -> int:
        """Run the task on root/mods, with the commands in root/bin put first."""
        return subprocess.run(
            ["bash", "install"],
            cwd=root,
            env={
                **os.environ,
                "PATH": f"{root / 'bin'}:{os.environ['PATH']}",
                "FACTORIO_MODS": str(root / "mods"),
            },
            capture_output=True,
        ).returncode

    def prepare(self, root: Path, *installed: str) -> None:
        """Build two mods in version 0.2.0, and put other files into the mods folder."""
        copy_task("install", root)
        for folder in ("dist", "mods"):
            (root / folder).mkdir()
        for name in ("mac-core_0.2.0.zip", "mac-tweaks_0.2.0.zip"):
            (root / "dist" / name).write_text("new")
        for name in installed:
            (root / "mods" / name).write_text("old")

    def found(self, root: Path) -> dict[str, str]:
        """Read the mods folder."""
        return {path.name: path.read_text() for path in (root / "mods").iterdir()}

    def test_replaces_other_versions_and_nothing_else(self) -> None:
        """Names of other mods may start the same."""
        with TemporaryDirectory(prefix="it's [a] test ") as folder:
            root = Path(folder)
            others = (
                "mac-core-extra_0.1.0.zip",
                "mac-core_2x_0.1.0.zip",
                "mac-core_0.1.0.zip.bak",
                "mod-list.json",
            )
            versions = ("mac-core_0.1.0.zip", "mac-core_0.2.0.zip", "mac-core_10.0.0.zip")
            self.prepare(root, *others, *versions)
            self.assertEqual(self.install(root), 0)
            self.assertEqual(
                self.found(root),
                {
                    **dict.fromkeys(others, "old"),
                    "mac-core_0.2.0.zip": "new",
                    "mac-tweaks_0.2.0.zip": "new",
                },
            )

    def test_changes_nothing_when_a_copy_fails(self) -> None:
        """Such as on a full disk."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root, "mac-core_0.1.0.zip", "mac-tweaks_0.1.0.zip")
            write_command(
                root / "bin",
                "cp",
                'case "$*" in *tweaks*) echo >"$2"; exit 1 ;; esac; exec /bin/cp "$@"',
            )
            self.assertNotEqual(self.install(root), 0)
            self.assertEqual(
                self.found(root),
                {"mac-core_0.1.0.zip": "old", "mac-tweaks_0.1.0.zip": "old"},
            )

    def test_keeps_the_old_zip_until_the_new_one_is_there(self) -> None:
        """Whatever fails, no mod may be missing."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root, "mac-core_0.1.0.zip", "mac-tweaks_0.1.0.zip")
            write_command(
                root / "bin",
                "mv",
                'case "$*" in *tweaks*) exit 1 ;; esac; exec /bin/mv "$@"',
            )
            self.assertNotEqual(self.install(root), 0)
            self.assertEqual(
                self.found(root),
                {"mac-core_0.2.0.zip": "new", "mac-tweaks_0.1.0.zip": "old"},
            )


class Setup(unittest.TestCase):
    """How the setup replaces the types of Factorio."""

    def setup_types(self, root: Path, generator: str) -> int:
        """Run the task with a script in place of fmtk. Its $1 is the target."""
        copy_task("setup", root)
        (root / "game" / "data").mkdir(parents=True)
        (root / "game" / "doc-html").mkdir()
        (root / "game" / "doc-html" / "runtime-api.json").touch()
        write_command(
            root / "bin",
            "mise",
            f'case "$*" in *fmtk*) shift 8; {generator} ;; esac',
        )
        return subprocess.run(
            ["bash", "setup"],
            cwd=root,
            env={
                **os.environ,
                "PATH": f"{root / 'bin'}:{os.environ['PATH']}",
                "FACTORIO_DATA": str(root / "game" / "data"),
            },
            capture_output=True,
        ).returncode

    def test_replaces_the_types(self) -> None:
        """Nothing of an older game may stay."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".types").mkdir()
            (root / ".types" / "old").touch()
            self.assertEqual(self.setup_types(root, 'mkdir "$1"; touch "$1/new"'), 0)
            self.assertEqual(
                sorted(path.name for path in (root / ".types").iterdir()),
                ["__base__", "__core__", "new"],
            )

    def test_keeps_the_types_when_it_fails(self) -> None:
        """Half of them would fail the type check with hundreds of errors."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".types").mkdir()
            (root / ".types" / "old").touch()
            self.assertNotEqual(self.setup_types(root, 'mkdir "$1"; exit 1'), 0)
            self.assertEqual([path.name for path in root.glob(".types*/*")], ["old"])
            self.assertEqual([path.name for path in root.glob(".types*")], [".types"])


class Render(unittest.TestCase):
    """How the render looks after its jobs. A script stands in for uv."""

    def start(self, root: Path, uv: str) -> subprocess.Popen[str]:
        """Render the gauge with a shell script in place of uv."""
        copy_task("render", root)
        write_command(root / "bin", "uv", uv)
        return subprocess.Popen(
            ["bash", "render"],
            cwd=root,
            env={
                **os.environ,
                "PATH": f"{root / 'bin'}:{os.environ['PATH']}",
                "WORK": str(root / "work"),
                "usage_what": "gauge",
            },
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )

    def assert_all_end(self, pids: Path) -> None:
        """Wait for the processes in a file to end, but not for long."""
        for pid in map(int, pids.read_text().split()):
            for _ in range(20):
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    break
                time.sleep(0.1)
            else:
                os.kill(pid, signal.SIGKILL)
                self.fail("a job is still running")

    def test_ends_its_jobs_on_ctrl_c(self) -> None:
        """Bash lets background jobs ignore Ctrl-C."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            pids = root / "pids"
            render = self.start(
                root,
                f"case $* in *mac_tweaks_art*) echo $$ >>'{pids}'; exec sleep 30 ;; esac",
            )
            for _ in range(50):
                if pids.exists() and len(pids.read_text().split()) == 5:
                    break
                time.sleep(0.1)
            os.killpg(render.pid, signal.SIGINT)
            render.communicate(timeout=10)
            self.assertEqual(render.returncode, 130)
            self.assert_all_end(pids)

    def test_says_where_the_log_is_when_a_job_fails(self) -> None:
        """The other jobs end too, and nothing is packed."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            pids, packed = root / "pids", root / "packed"
            render = self.start(
                root,
                f"""case $* in
                *north*slider*) sleep 1; exit 3 ;;
                *mac_tweaks_art.pack*) touch '{packed}' ;;
                *mac_tweaks_art*) echo $$ >>'{pids}'; exec sleep 30 ;;
                esac""",
            )
            output, _ = render.communicate(timeout=60)
            self.assertNotEqual(render.returncode, 0)
            self.assertIn(str(root / "work" / "render.log"), output)
            self.assertFalse(packed.exists())
            self.assert_all_end(pids)
