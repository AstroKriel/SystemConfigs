## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import json
import os
import subprocess
import sys
import unittest

from pathlib import Path

## local
from scripts.setup import save_reference_links
from system_configs import project_dirs
from utests.config_pipeline import make_configs

##
## === HELPERS
## each test runs the real commands in a process of its own, on a copy of the project, with a temporary home folder.
##

## the profiles are for other machines than the one that runs the tests, so the machine is made to match, with
## every program installed.
RUN_CODE = """
import sys
from system_configs import user_interface
from system_configs.config_pipeline import detect_system_state, system_state
platform_tags = tuple(sys.argv.pop(1).split(","))
detect_system_state.detect_system_state = lambda *, configs: system_state.SystemState(
    platform_tags=platform_tags,
    package_managers=(),
    installed_configs=tuple(config.config_name for config in configs),
)
user_interface.main()
"""
PLATFORM_TAGS_BY_PROFILE: dict[str, str] = {
    "arch-x11": "linux,arch",
    "macos": "macos",
    "remote-pbs": "linux",
    "remote-slurm": "linux",
    "ubuntu-mint": "linux,ubuntu",
}


class _TestMachine:
    """A copy of the project beside a temporary home folder."""

    def __init__(
        self,
        *,
        test_case: unittest.TestCase,
        profile_name: str,
    ) -> None:
        temporary_dir = make_configs.make_temporary_dir(test_case=test_case).resolve()
        self.platform_tags: str = PLATFORM_TAGS_BY_PROFILE[profile_name]
        self.project_dir: Path = temporary_dir / "project"
        self.home_dir: Path = temporary_dir / "home"
        self.project_dir.mkdir()
        self.home_dir.mkdir()
        save_reference_links._copy_project(
            project_dir=project_dirs.SOURCES.root,
            project_copy_dir=self.project_dir,
            profile_name=profile_name,
        )

    def run(
        self,
        *args: str,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            args=[sys.executable, "-c", RUN_CODE, self.platform_tags, *args],
            env={
                "HOME": str(self.home_dir),
                "PATH": os.environ["PATH"],
                "PYTHONPATH": str(self.project_dir / "src"),
            },
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )

    def run_and_check(
        self,
        *args: str,
    ) -> str:
        result = self.run(*args)
        if result.returncode != 0:
            raise AssertionError(f"`{' '.join(args)}` failed:\n{result.stdout}")
        return result.stdout

    def get_links(
        self,
    ) -> dict[str, str]:
        """Return the source of each link in the home folder, by target, as in the reference links."""
        links = save_reference_links._find_links(home_dir=self.home_dir)
        return {
            f"~/{_target_path.relative_to(self.home_dir)}": str(_source_path.relative_to(self.project_dir))
            for _target_path, _source_path in links.items()
        }

    def get_files(
        self,
    ) -> dict[str, tuple[int, str]]:
        """Return when each file in the home folder last changed, and where it links to or what it holds."""
        files: dict[str, tuple[int, str]] = {}
        for folder_name, subfolder_names, file_names in os.walk(self.home_dir):
            for item_name in subfolder_names + file_names:
                item_path = Path(folder_name) / item_name
                item_name = str(item_path.relative_to(self.home_dir))
                if item_name.startswith(".huginn_logs"):
                    continue
                if item_path.is_symlink():
                    files[item_name] = (item_path.lstat().st_mtime_ns, str(item_path.readlink()))
                elif item_path.is_file():
                    files[item_name] = (item_path.stat().st_mtime_ns, item_path.read_text())
        return files

    def get_recorded_names(
        self,
    ) -> list[str]:
        record_path = self.home_dir / ".local/state/system-configs/link-record.json"
        raw_links = json.loads(record_path.read_text())["links"]
        return sorted({_raw_link["config_name"] for _raw_link in raw_links})


def _load_home_links(
    *,
    profile_name: str,
) -> dict[str, str]:
    """Return the reference links in the home folder; the others need `sudo`, so a temporary home leaves them out."""
    reference_links = save_reference_links.load_reference_links(profile_name=profile_name)
    return {_target: _source for _target, _source in reference_links.items() if _target.startswith("~/")}


##
## === TEST SUITE
##


class TestUserInterface_Apply(unittest.TestCase):

    def test_apply_matches_the_older_scripts_then_changes_nothing_then_is_undone(
        self,
    ) -> None:
        for profile_name in save_reference_links.PROFILE_NAMES:
            with self.subTest(profile_name=profile_name):
                machine = _TestMachine(
                    test_case=self,
                    profile_name=profile_name,
                )
                expected_links = _load_home_links(profile_name=profile_name)
                machine.run_and_check("apply", "--links-only")
                self.assertEqual(machine.get_links(), expected_links)
                files = machine.get_files()
                output = machine.run_and_check("apply", "--links-only")
                self.assertIn("everything was already in place", output)
                self.assertNotIn("run-", output)
                self.assertEqual(machine.get_files(), files)
                for config_name in machine.get_recorded_names():
                    machine.run_and_check("unlink", config_name)
                self.assertEqual(machine.get_links(), {})

    def test_files_that_were_there_come_back_after_unlinking(
        self,
    ) -> None:
        machine = _TestMachine(
            test_case=self,
            profile_name="ubuntu-mint",
        )
        (machine.home_dir / ".zshrc").write_text("mine\n")
        (machine.home_dir / ".bashrc").write_text("came with ubuntu\n")
        (machine.home_dir / ".config/tmux").mkdir(parents=True)
        (machine.home_dir / ".config/tmux/tmux.conf").write_text("mine too\n")
        (machine.home_dir / ".shell_paths").symlink_to(machine.home_dir / ".zshrc")
        files = machine.get_files()
        machine.run_and_check("apply", "--links-only")
        self.assertTrue((machine.home_dir / ".zshrc").is_symlink())
        self.assertEqual((machine.home_dir / ".bashrc").read_text(), "came with ubuntu\n")
        for config_name in ("shell-common", "tmux", "zsh"):
            machine.run_and_check("unlink", config_name)
        files_after = machine.get_files()
        del files_after[".local/state/system-configs/link-record.json"]
        self.assertEqual(files_after, files)

    def test_links_of_the_other_shell_are_removed(
        self,
    ) -> None:
        ## as on a machine set up by the older scripts, which kept no record.
        machine = _TestMachine(
            test_case=self,
            profile_name="ubuntu-mint",
        )
        (machine.home_dir / ".bashrc").symlink_to(machine.project_dir / "configs/shell/bash/bashrc")
        machine.run_and_check("apply", "--links-only")
        self.assertFalse(os.path.lexists(machine.home_dir / ".bashrc"))

    def test_link_that_left_the_manifest_is_removed(
        self,
    ) -> None:
        machine = _TestMachine(
            test_case=self,
            profile_name="macos",
        )
        machine.run_and_check("apply", "--links-only")
        rule_path = next((machine.project_dir / "configs/rules/writing").rglob("*.md"))
        rule_path.unlink()
        machine.run_and_check("apply", "--links-only")
        target_path = machine.home_dir / ".rules" / rule_path.relative_to(machine.project_dir / "configs/rules")
        self.assertFalse(os.path.lexists(target_path))

    def test_machine_linked_to_another_clone_is_left_alone(
        self,
    ) -> None:
        machine = _TestMachine(
            test_case=self,
            profile_name="ubuntu-mint",
        )
        other_source_path = machine.project_dir.parent / "other-clone/configs/shell/zsh/zshrc"
        other_source_path.parent.mkdir(parents=True)
        other_source_path.touch()
        (machine.home_dir / ".zshrc").symlink_to(other_source_path)
        files = machine.get_files()
        result = machine.run("apply", "--links-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"run this from {machine.project_dir.parent / 'other-clone'}", result.stdout)
        self.assertEqual(machine.get_files(), files)

    def test_apply_without_links_only_changes_nothing(
        self,
    ) -> None:
        machine = _TestMachine(
            test_case=self,
            profile_name="ubuntu-mint",
        )
        self.assertNotEqual(machine.run("apply").returncode, 0)
        self.assertEqual(machine.get_files(), {})


class TestUserInterface_NothingChanges(unittest.TestCase):

    def test_looking_and_dry_runs_change_nothing(
        self,
    ) -> None:
        machine = _TestMachine(
            test_case=self,
            profile_name="ubuntu-mint",
        )
        (machine.home_dir / ".zshrc").write_text("mine\n")
        files = machine.get_files()
        machine.run_and_check("list-configs")
        machine.run_and_check("check")
        machine.run_and_check("--dry-run", "apply", "--links-only")
        machine.run_and_check("--dry-run", "link", "zsh")
        self.assertEqual(machine.get_files(), files)

    def test_one_problem_stops_the_whole_run(
        self,
    ) -> None:
        machine = _TestMachine(
            test_case=self,
            profile_name="arch-x11",
        )
        (machine.project_dir / "configs/editors/zed/settings/broken.jsonc").write_text("{")
        (machine.home_dir / ".config").symlink_to(machine.project_dir / "configs")
        result = machine.run("apply", "--links-only")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("broken.jsonc", result.stdout)
        self.assertIn("unlink that folder first", result.stdout)
        self.assertEqual(list(machine.get_links()), ["~/.config"])


class TestUserInterface_OneConfig(unittest.TestCase):

    def test_config_outside_the_profile_can_be_linked_and_unlinked(
        self,
    ) -> None:
        machine = _TestMachine(
            test_case=self,
            profile_name="ubuntu-mint",
        )
        machine.run_and_check("link", "zed")
        self.assertEqual(
            set(machine.get_links()),
            {"~/.config/zed/settings.json", "~/.config/zed/keymap.json"},
        )
        self.assertIn("linked, but not in the profile", machine.run_and_check("list-configs"))
        output = machine.run_and_check("apply", "--links-only")
        self.assertIn("unlink zed", output)
        machine.run_and_check("unlink", "zed")
        self.assertNotIn("~/.config/zed/settings.json", machine.get_links())

    def test_unknown_config_is_rejected(
        self,
    ) -> None:
        machine = _TestMachine(
            test_case=self,
            profile_name="ubuntu-mint",
        )
        for command in ("link", "unlink"):
            with self.subTest(command=command):
                self.assertNotEqual(machine.run(command, "zzz").returncode, 0)

    def test_file_that_replaced_a_link_is_left_alone(
        self,
    ) -> None:
        machine = _TestMachine(
            test_case=self,
            profile_name="ubuntu-mint",
        )
        machine.run_and_check("link", "zsh")
        (machine.home_dir / ".zshrc").unlink()
        (machine.home_dir / ".zshrc").write_text("mine\n")
        machine.run_and_check("unlink", "zsh")
        self.assertEqual((machine.home_dir / ".zshrc").read_text(), "mine\n")


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
