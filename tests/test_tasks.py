"""Tests of the tasks in .mise/tasks/, on scratch folders. Factorio isn't needed."""

import contextlib
import importlib.util
import io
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

OLD_ZIP: Final = "factorio-macintacos-tweaks_0.8.0.zip"


def load_task(name: str) -> ModuleType:
    """Import a task, which has no .py at the end of its name."""
    sys.dont_write_bytecode = True
    loader = SourceFileLoader(name, str(TASKS / name))
    spec = importlib.util.spec_from_loader(name, loader)
    assert spec
    module = importlib.util.module_from_spec(spec)
    # A dataclass looks for its module there.
    with (
        mock.patch.dict(sys.modules, {name: module}),
        mock.patch.object(sys, "path", [str(ROOT), *sys.path]),
    ):
        loader.exec_module(module)
    return module


class Changelog(unittest.TestCase):
    """What the build says about a changelog."""

    def test_accepts_what_the_game_reads(self) -> None:
        """Dates and categories are optional, and an entry may say anything."""
        build = load_task("build")
        for text in (
            CHANGELOG,
            CHANGELOG.replace("\nVersion: 0.1.0", "\nVersion: 0.1.0\n"),
            CHANGELOG.replace("One entry.", "Needs Version: 3 of it."),
        ):
            with self.subTest(text=text):
                self.assertEqual(list(build.changelog_problems(text)), [])

    def test_names_the_line_the_game_would_refuse(self) -> None:
        """Each rule of changelog-format.html, broken once."""
        build = load_task("build")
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
            target = load_task("build").pack(mod, Path(folder, "dist"))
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
                load_task("build").pack(mod, dist)
            self.assertEqual(list(dist.iterdir()), [])

    def test_clears_old_zips_beside_another_build(self) -> None:
        """The other build may delete one between the search and the deletion."""
        with TemporaryDirectory() as folder:
            dist = Path(folder)
            old, new = dist / "mac-core_0.1.0.zip", dist / "mac-core_0.2.0.zip"
            new.touch()
            with mock.patch.object(Path, "glob", return_value=[old, new]):
                load_task("build").clear_old(dist, [new])
            self.assertEqual(list(dist.iterdir()), [new])


def copy_task(name: str, root: Path) -> None:
    """Put a task and what it reads into a folder, where it can't touch the real one."""
    shutil.copytree(ROOT / "scripts", root / "scripts")
    shutil.copy(TASKS / name, root / name)


def wait_for_lines(path: Path, count: int) -> None:
    """Wait until scripts have written that many lines, but not for long."""
    for _ in range(50):
        if path.exists() and len(path.read_text().split()) == count:
            break
        time.sleep(0.1)


def assert_all_end(test: unittest.TestCase, pids: Path) -> None:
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
            test.fail("a job is still running")


def write_command(folder: Path, name: str, script: str) -> None:
    """Put a shell script in front of a program that a task calls."""
    folder.mkdir(exist_ok=True)
    (folder / name).write_text(f"#!/bin/sh\n{script}\n")
    (folder / name).chmod(0o755)


class Results(unittest.TestCase):
    """What the test task tells about a run, and with which status it ends."""

    def test_shows_failures_and_the_result(self) -> None:
        """The game writes the time in front, and much that nobody needs."""
        log = "1.0 Loading\n1.5 FAIL gauge: no lamp\n2.0 RESULT 3 checks, 1 failed\nBye\n"
        self.assertEqual(
            load_task("test").summarize(log, 1),
            (["FAIL gauge: no lamp", "RESULT 3 checks, 1 failed"], 1),
        )

    def test_shows_the_end_of_the_log_without_a_result(self) -> None:
        """The game may stop halfway and still say that all is well."""
        log = "".join(f"line {number}\n" for number in range(40))
        lines, status = load_task("test").summarize(f"FAIL early\n{log}", 0)
        self.assertEqual(lines, ["FAIL early", *(f"line {n}" for n in range(10, 40))])
        self.assertEqual(status, 1)

    def test_keeps_the_status_of_the_game(self) -> None:
        """A crash after the result is still a crash."""
        for returncode, status in ((0, 0), (3, 3), (-11, 139)):
            with self.subTest(returncode):
                self.assertEqual(
                    load_task("test").summarize(
                        "RESULT 1 checks, 0 failed\n", returncode
                    ),
                    (["RESULT 1 checks, 0 failed"], status),
                )


class TimeLimit(unittest.TestCase):
    """What the test task does with a run that never ends."""

    def test_ends_the_run_and_says_so(self) -> None:
        """The other runs keep their results."""
        with TemporaryDirectory() as folder:
            homes = [Path(folder, name) for name in ("fast", "stuck")]
            for home in homes:
                home.mkdir()
            write_command(
                Path(folder, "bin"),
                "factorio",
                """case $2 in *stuck*) echo waiting; exec sleep 30 ;; esac
                echo RESULT 1 checks""",
            )
            game = str(Path(folder, "bin", "factorio"))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                statuses = load_task("test").play(game, dict.fromkeys(homes, ()), 1)
            self.assertEqual(sorted(statuses), [0, 142])
            self.assertEqual(
                output.getvalue().splitlines(),
                [
                    "fast                   RESULT 1 checks",
                    "stuck                  waiting",
                    "stuck                  stopped after 1 seconds",
                ],
            )


class EnabledMods(unittest.TestCase):
    """Which of the player's mods the test of a save loads."""

    def test_leaves_out_what_the_build_replaces(self) -> None:
        """Names of other mods may have an underscore and a digit, too."""
        with TemporaryDirectory() as folder:
            for name in (
                ".DS_Store",
                "factorio-macintacos-tweaks_0.8.0.zip",
                "folder-mod",
                "mac-core",
                "mac-core_0.1.0.zip",
                "mac-tweaks-tests",
                "mod-list.json",
                "mod-settings.dat",
                "mac-core_2x_0.1.0.zip",
            ):
                Path(folder, name).touch()
            found = load_task("test").other_mods(Path(folder), {"mac-core"})
            self.assertEqual(
                sorted(path.name for path in found),
                ["folder-mod", "mac-core_2x_0.1.0.zip"],
            )


class Test(unittest.TestCase):
    """How the test task runs the game. A script stands in for it."""

    def start(self, root: Path, game: str) -> subprocess.Popen[str]:
        """Start all runs with a shell script in place of the game."""
        copy_task("test", root)
        (root / "tests" / "saves").mkdir(parents=True)
        (root / "tests" / "saves" / "mac-tweaks-0.8.0.zip").touch()
        (root / "tmp").mkdir()
        write_command(root / "bin", "factorio", game)
        return subprocess.Popen(
            [sys.executable, "test"],
            cwd=root,
            env={
                **os.environ,
                "FACTORIO_BINARY": str(root / "bin" / "factorio"),
                "FACTORIO_DATA": str(root / "data"),
                "FACTORIO_MODS": str(root / "mods"),
                "PYTHONPATH": str(root),
                "TMPDIR": str(root / "tmp"),
                "usage_save": "",
            },
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )

    def test_fails_when_one_run_fails(self) -> None:
        """The others still tell their results."""
        with TemporaryDirectory() as folder:
            task = self.start(
                Path(folder),
                """case $2 in */tabs/*) echo 'FAIL tabs: none'; code=1 ;; esac
                echo RESULT 1 checks; exit ${code:-0}""",
            )
            output, _ = task.communicate(timeout=20)
            self.assertEqual(task.returncode, 1)
            self.assertEqual(output.count("RESULT"), 7)
            self.assertIn("tabs                   FAIL tabs: none\n", output)

    def test_never_lets_the_game_send_a_crash_log(self) -> None:
        """It holds local paths, and with them the name of the player."""
        with TemporaryDirectory() as folder:
            task = self.start(
                Path(folder),
                'grep -qx enable-crash-log-uploading=false "$2" && echo RESULT 1 checks',
            )
            output, _ = task.communicate(timeout=20)
            self.assertEqual(task.returncode, 0, output)

    def test_ends_the_games_when_interrupted(self) -> None:
        """They run apart from the terminal, and leave nothing behind."""
        for ending in (signal.SIGINT, signal.SIGHUP):
            with self.subTest(ending.name), TemporaryDirectory() as folder:
                root = Path(folder)
                pids = root / "pids"
                task = self.start(root, f"echo $$ >>'{pids}'; exec sleep 30")
                wait_for_lines(pids, 7)
                os.killpg(task.pid, ending)
                output, _ = task.communicate(timeout=10)
                assert_all_end(self, pids)
                self.assertEqual((task.returncode, output), (130, ""))
                self.assertEqual(list((root / "tmp").iterdir()), [])

    def test_outlives_the_terminal_under_nohup(self) -> None:
        """That starts a program with the hangup ignored."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            pids = root / "pids"
            before = signal.signal(signal.SIGHUP, signal.SIG_IGN)
            try:
                task = self.start(
                    root, f"echo $$ >>'{pids}'; sleep 1; echo RESULT 1 checks"
                )
            finally:
                signal.signal(signal.SIGHUP, before)
            wait_for_lines(pids, 7)
            os.killpg(task.pid, signal.SIGHUP)
            output, _ = task.communicate(timeout=20)
            self.assertEqual(task.returncode, 0, output)


class Install(unittest.TestCase):
    """What the install does to the mods folder."""

    def install(self, root: Path, answer: str = "") -> subprocess.CompletedProcess[str]:
        """Run the task on root/mods, at a terminal if there is an answer to type."""
        keyboard, terminal = os.openpty()
        try:
            os.write(keyboard, answer.encode())
            return subprocess.run(
                [sys.executable, "install"],
                cwd=root,
                env={
                    **os.environ,
                    "FACTORIO_MODS": str(root / "mods"),
                    "PYTHONPATH": str(root),
                },
                stdin=terminal if answer else subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=20,
            )
        finally:
            os.close(keyboard)
            os.close(terminal)

    def install_on_full_disk(self, root: Path) -> None:
        """Run the task in this process, and check that it ends with the message."""
        with (
            contextlib.chdir(root),
            contextlib.redirect_stdout(io.StringIO()),
            mock.patch.dict(os.environ, {"FACTORIO_MODS": str(root / "mods")}),
            self.assertRaisesRegex(SystemExit, "disk full"),
        ):
            load_task("install").main()

    def prepare(self, root: Path, *installed: str) -> None:
        """Build two mods in version 0.2.0, and put other files into the mods folder."""
        copy_task("install", root)
        for folder in ("dist", "mods"):
            (root / folder).mkdir()
        for name in ("mac-core_0.2.0.zip", "mac-tweaks_0.2.0.zip"):
            (root / "dist" / name).write_text("new")
        for name in installed:
            (root / "mods" / name).write_text("old")

    def add_checkout(self, parent: Path) -> Path:
        """Put a folder with work in it where the old mod could be."""
        checkout = parent / "factorio-macintacos-tweaks"
        checkout.mkdir(parents=True)
        (checkout / "info.json").write_text("work")
        return checkout

    def mods_folder_contents(self, root: Path) -> dict[str, str]:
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
            self.assertEqual(self.install(root).returncode, 0)
            self.assertEqual(
                self.mods_folder_contents(root),
                {
                    **dict.fromkeys(others, "old"),
                    "mac-core_0.2.0.zip": "new",
                    "mac-tweaks_0.2.0.zip": "new",
                },
            )

    def test_fails_when_nothing_is_built(self) -> None:
        """Success would say that the mods are there."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root, "mac-core_0.1.0.zip")
            for package in (root / "dist").iterdir():
                package.unlink()
            task = self.install(root)
            self.assertEqual(task.returncode, 1)
            self.assertIn("dist/", task.stderr)
            self.assertEqual(
                self.mods_folder_contents(root), {"mac-core_0.1.0.zip": "old"}
            )

    def test_stops_at_an_unpacked_mod(self) -> None:
        """The game may load it instead, and it may be somebody's work."""
        for name in ("mac-tweaks", "mac-tweaks_0.1.0"):
            with self.subTest(name), TemporaryDirectory() as folder:
                root = Path(folder)
                self.prepare(root, "mac-core_0.1.0.zip")
                unpacked = root / "mods" / name
                unpacked.mkdir()
                (unpacked / "info.json").write_text("work")

                task = self.install(root)

                self.assertEqual(task.returncode, 1)
                self.assertIn(f"{unpacked} ", task.stderr)
                self.assertEqual((unpacked / "info.json").read_text(), "work")
                shutil.rmtree(unpacked)
                self.assertEqual(
                    self.mods_folder_contents(root), {"mac-core_0.1.0.zip": "old"}
                )

    def test_names_the_old_mod_when_nobody_can_answer(self) -> None:
        """The new ones refuse to load next to it, but only a yes may remove it."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root, OLD_ZIP)
            task = self.install(root)
            self.assertEqual(task.returncode, 0)
            self.assertIn(str(root / "mods" / OLD_ZIP), task.stderr)
            self.assertEqual(self.mods_folder_contents(root)[OLD_ZIP], "old")

    def test_asks_nothing_without_an_old_mod(self) -> None:
        """A question would take the no for an answer, and install nothing."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root)
            task = self.install(root, "n\n")
            self.assertEqual(task.returncode, 0, task.stderr)
            self.assertEqual(
                self.mods_folder_contents(root),
                {"mac-core_0.2.0.zip": "new", "mac-tweaks_0.2.0.zip": "new"},
            )

    def test_removes_the_old_mod_after_a_yes(self) -> None:
        """A backup stays, because the game doesn't load it."""
        backups = (f"{OLD_ZIP}.bak", "factorio-macintacos-tweaks_0.8.0-my-backup.zip")
        for answer in ("y\n", "Yes\n"):
            with self.subTest(answer), TemporaryDirectory() as folder:
                root = Path(folder)
                self.prepare(root, OLD_ZIP, *backups)
                task = self.install(root, answer)
                self.assertEqual(task.returncode, 0, task.stderr)
                mods = root / "mods"
                self.assertIn(
                    f"\ninto {mods}.\ndeleted {mods / OLD_ZIP}\nRestart ", task.stdout
                )
                self.assertEqual(
                    self.mods_folder_contents(root),
                    {
                        **dict.fromkeys(backups, "old"),
                        "mac-core_0.2.0.zip": "new",
                        "mac-tweaks_0.2.0.zip": "new",
                    },
                )

    def test_changes_nothing_without_a_yes(self) -> None:
        """Only a clear yes may delete something."""
        for answer in (
            "n\n",
            "\n",
            "what\n",
            "\x04",  # Ctrl-D
        ):
            with self.subTest(answer), TemporaryDirectory() as folder:
                root = Path(folder)
                self.prepare(root, OLD_ZIP, "mac-core_0.1.0.zip")
                task = self.install(root, answer)
                self.assertEqual(task.returncode, 1)
                self.assertNotIn("Traceback", task.stderr)
                self.assertEqual(
                    self.mods_folder_contents(root),
                    {OLD_ZIP: "old", "mac-core_0.1.0.zip": "old"},
                )

    def test_moves_an_old_checkout_out_of_the_mods_folder(self) -> None:
        """The mod used to be cloned there, so it may hold work."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root)
            checkout = self.add_checkout(root / "mods")

            task = self.install(root, "y\n")

            self.assertEqual(task.returncode, 0, task.stderr)
            self.assertIn(f"moved {checkout} to {root / checkout.name}\n", task.stdout)
            self.assertEqual((root / checkout.name / "info.json").read_text(), "work")
            self.assertEqual(
                self.mods_folder_contents(root),
                {"mac-core_0.2.0.zip": "new", "mac-tweaks_0.2.0.zip": "new"},
            )

    def test_deletes_only_the_link_to_an_old_checkout(self) -> None:
        """A relative link would point nowhere after a move."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root)
            checkout = self.add_checkout(root / "code")
            link = root / "mods" / checkout.name
            link.symlink_to(Path("..", "code", checkout.name))

            task = self.install(root, "y\n")

            self.assertEqual(task.returncode, 0, task.stderr)
            self.assertIn(f"delete the link {link}", task.stdout)
            self.assertEqual((checkout / "info.json").read_text(), "work")
            self.assertFalse((root / checkout.name).is_symlink())
            self.assertEqual(
                self.mods_folder_contents(root),
                {"mac-core_0.2.0.zip": "new", "mac-tweaks_0.2.0.zip": "new"},
            )

    def test_stops_when_an_old_checkout_has_nowhere_to_go(self) -> None:
        """The new mods would end up next to the old one, and refuse to load."""
        for in_the_way in ("folder", "dangling link"):
            with self.subTest(in_the_way), TemporaryDirectory() as folder:
                root = Path(folder)
                self.prepare(root, OLD_ZIP)
                checkout = self.add_checkout(root / "mods")
                taken = root / checkout.name
                if in_the_way == "folder":
                    self.add_checkout(root)
                else:
                    taken.symlink_to("nowhere")

                task = self.install(root, "y\n")

                self.assertEqual(task.returncode, 1)
                self.assertIn(f"{checkout} ", task.stderr)
                self.assertIn(f"{taken} ", task.stderr)
                self.assertTrue(taken.exists(follow_symlinks=False))
                self.assertEqual((checkout / "info.json").read_text(), "work")
                shutil.rmtree(checkout)
                self.assertEqual(self.mods_folder_contents(root), {OLD_ZIP: "old"})

    def test_installs_when_nobody_can_answer_and_a_checkout_cannot_move(self) -> None:
        """Nothing moves then, so nothing is in the way."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root)
            checkout = self.add_checkout(root / "mods")
            self.add_checkout(root)
            task = self.install(root)
            self.assertEqual(task.returncode, 0, task.stderr)
            self.assertIn(str(checkout), task.stderr)
            self.assertTrue((root / "mods" / "mac-core_0.2.0.zip").exists())

    def test_says_what_is_left_when_the_removal_fails(self) -> None:
        """The new mods are there by then, and refuse to load next to the old one."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root)
            checkout = self.add_checkout(root / "mods")
            root.chmod(0o500)
            try:
                task = self.install(root, "y\n")
            finally:
                root.chmod(0o700)
            self.assertEqual(task.returncode, 1)
            self.assertIn("new mods are installed", task.stderr)
            self.assertNotIn("Restart", task.stdout)
            self.assertIn(str(checkout), task.stderr)
            self.assertEqual((checkout / "info.json").read_text(), "work")
            self.assertTrue((root / "mods" / "mac-core_0.2.0.zip").exists())

    def test_keeps_the_old_mod_when_the_new_ones_fail(self) -> None:
        """The player would be left with neither."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root, OLD_ZIP)
            unreadable = root / "dist" / "mac-tweaks_0.2.0.zip"
            unreadable.unlink()
            unreadable.mkdir()
            self.assertEqual(self.install(root, "y\n").returncode, 1)
            self.assertEqual(self.mods_folder_contents(root), {OLD_ZIP: "old"})

    def test_changes_nothing_when_a_copy_fails(self) -> None:
        """Such as on a full disk."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root, "mac-core_0.1.0.zip", "mac-tweaks_0.1.0.zip")
            copyfile = shutil.copyfile

            def copy_half(source: Path, target: Path) -> None:
                if "tweaks" in source.name:
                    target.touch()
                    raise OSError("disk full")
                copyfile(source, target)

            with mock.patch.object(shutil, "copyfile", copy_half):
                self.install_on_full_disk(root)
            self.assertEqual(
                self.mods_folder_contents(root),
                {"mac-core_0.1.0.zip": "old", "mac-tweaks_0.1.0.zip": "old"},
            )

    def test_keeps_the_old_zip_until_the_new_one_is_there(self) -> None:
        """Whatever fails, no mod may be missing."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.prepare(root, "mac-core_0.1.0.zip", "mac-tweaks_0.1.0.zip")
            replace = Path.replace

            def replace_some(source: Path, target: Path) -> Path:
                if "tweaks" in source.name:
                    raise OSError("disk full")
                return replace(source, target)

            with mock.patch.object(Path, "replace", replace_some):
                self.install_on_full_disk(root)
            self.assertEqual(
                self.mods_folder_contents(root),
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
            [sys.executable, "render"],
            cwd=root,
            env={
                **os.environ,
                "PATH": f"{root / 'bin'}:{os.environ['PATH']}",
                "PYTHONPATH": str(root),
                "WORK": str(root / "work"),
                "usage_what": "gauge",
            },
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )

    def test_ends_its_jobs_when_interrupted(self) -> None:
        """They run apart from the terminal, so the task has to end them."""
        for ending in (signal.SIGINT, signal.SIGHUP):
            with self.subTest(ending.name), TemporaryDirectory() as folder:
                root = Path(folder)
                pids = root / "pids"
                render = self.start(
                    root,
                    f"""case $* in
                    *mac_tweaks_art*) echo $$ >>'{pids}'; exec sleep 30 ;;
                    esac""",
                )
                wait_for_lines(pids, 5)
                os.killpg(render.pid, ending)
                render.communicate(timeout=10)
                assert_all_end(self, pids)
                self.assertEqual(render.returncode, 130)

    def test_ends_like_a_shell_when_a_program_is_killed(self) -> None:
        """The status is 128 and the number of the signal."""
        with TemporaryDirectory() as folder:
            render = self.start(Path(folder), "kill -9 $$")
            render.communicate(timeout=10)
            self.assertEqual(render.returncode, 137)

    def test_says_where_the_log_is_when_a_job_fails(self) -> None:
        """It doesn't wait for the jobs before it. They end too, and nothing is packed."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            pids, packed = root / "pids", root / "packed"
            render = self.start(
                root,
                f"""case $* in
                *iconlit*) sleep 1; exit 3 ;;
                *mac_tweaks_art.pack*) touch '{packed}' ;;
                *mac_tweaks_art*) echo $$ >>'{pids}'; exec sleep 30 ;;
                esac""",
            )
            output, _ = render.communicate(timeout=10)
            self.assertNotEqual(render.returncode, 0)
            self.assertIn(str(root / "work" / "render.log"), output)
            self.assertFalse(packed.exists())
            assert_all_end(self, pids)
