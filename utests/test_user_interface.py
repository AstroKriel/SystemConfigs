## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import json
import os
import shutil
import subprocess
import sys
import unittest

from pathlib import Path

## personal
from huginn import manage_cli

## local
from scripts.setup import save_reference_links
from system_configs import project_dirs, user_interface
from utests.config_pipeline import make_configs

##
## === HELPERS
## each test runs the real commands in a process of its own, on a copy of the project, with a temporary home folder.
##

## the profiles are for other machines than the one that runs the tests, so the machine is made to match, with
## every program installed, except those a test names as missing.
RUN_CODE = """
import os, pathlib, pwd, sys, types
from system_configs import user_interface
from system_configs.config_pipeline import detect_system_state, system_state
platform_tags = tuple(sys.argv.pop(1).split(","))
missing_configs = sys.argv.pop(1).split(",")
login_shell_path = sys.argv.pop(1)
if login_shell_path:
    pwd.getpwuid = lambda user_id: types.SimpleNamespace(
        pw_dir=os.environ["HOME"],
        pw_name="tester",
        pw_shell=pathlib.Path(login_shell_path).read_text().strip(),
    )
detect_system_state.detect_system_state = lambda *, configs, profile: system_state.SystemState(
    platform_tags=platform_tags,
    package_managers=("apt",),
    installed_configs=tuple(config.config_name for config in configs if config.config_name not in missing_configs),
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
        self.programs_dir: Path = temporary_dir / "programs"
        self.missing_configs: tuple[str, ...] = ()
        self.login_shell_path: Path | None = None
        self.programs_dir.mkdir()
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
        answer: str = "",
    ) -> subprocess.CompletedProcess[str]:
        """Run one command, with `answer` as what the user types."""
        return subprocess.run(
            args=[
                sys.executable,
                "-c",
                RUN_CODE,
                self.platform_tags,
                ",".join(self.missing_configs),
                str(self.login_shell_path or ""),
                *args,
            ],
            input=answer,
            env={
                "HOME": str(self.home_dir),
                "PATH": f"{self.programs_dir}:{os.environ['PATH']}",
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

    def make_home_real(
        self,
        *,
        failing_package: str | None = None,
    ) -> None:
        """
        Make the temporary home folder count as the real one of a user who logs in with bash.

        So that nothing on the machine that runs the tests changes, `sudo` only writes down how it was
        called, changes the login shell of the pretend user, and fails for one package; `git` clones
        nothing.
        """
        subprocess.run(
            args=["git", "init", "--quiet", str(self.project_dir)],
            check=True,
        )
        self.login_shell_path = self.programs_dir / "login-shell"
        self.login_shell_path.write_text("/bin/bash")
        save_reference_links._write_program(
            program_path=self.programs_dir / "sudo",
            command=(
                f"echo \"$*\" >> '{self.programs_dir / 'sudo.log'}'\n"
                f"case \"$*\" in *' {failing_package}') exit 1;; esac\n"
                f"if [ \"$1\" = chsh ]; then echo \"$3\" > '{self.login_shell_path}'; fi"
            ),
        )
        save_reference_links._write_program(
            program_path=self.programs_dir / "git",
            command=(
                "if [ \"$1\" = clone ]; then for target in \"$@\"; do :; done; mkdir -p \"$target\"; exit; fi\n"
                f"exec '{shutil.which('git')}' \"$@\""
            ),
        )

    def get_sudo_calls(
        self,
    ) -> list[str]:
        log_path = self.programs_dir / "sudo.log"
        if log_path.exists():
            return log_path.read_text().splitlines()
        else:
            return []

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
        target_path = machine.home_dir / ".zsh_prompt"
        self.assertTrue(target_path.is_symlink())
        manifest_path = machine.project_dir / "configs/shell/zsh/_manifest.toml"
        link_text = '[[link]]\nsource = "zsh_prompt"\ntarget = "~/.zsh_prompt"\nmode   = "link"\n'
        manifest_text = manifest_path.read_text()
        self.assertIn(link_text, manifest_text)
        manifest_path.write_text(manifest_text.replace(link_text, ""))
        (manifest_path.parent / "zsh_prompt").unlink()
        machine.run_and_check("apply", "--links-only")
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


class TestUserInterface_Installs(unittest.TestCase):

    def _make_machine(
        self,
        *,
        failing_package: str | None = None,
    ) -> _TestMachine:
        """Return an Ubuntu machine without zsh and tmux, with a home folder that counts as real."""
        machine = _TestMachine(
            test_case=self,
            profile_name="ubuntu-mint",
        )
        machine.missing_configs = ("zsh", "tmux")
        machine.make_home_real(failing_package=failing_package)
        return machine

    def test_yes_installs_only_what_is_missing_then_links(
        self,
    ) -> None:
        machine = self._make_machine()
        result = machine.run("apply", answer="y\n")
        self.assertEqual(result.returncode, 0, result.stdout)
        *install_calls, login_shell_call = machine.get_sudo_calls()
        self.assertEqual(
            install_calls,
            [
                "apt-get update",
                "apt-get install --yes --no-upgrade tmux",
                "apt-get install --yes --no-upgrade zsh",
            ],
        )
        self.assertRegex(login_shell_call, r"^chsh -s /.*/zsh tester$")
        self.assertTrue((machine.home_dir / ".config/tmux/plugins/tpm").is_dir())
        self.assertEqual(machine.get_links(), _load_home_links(profile_name="ubuntu-mint"))

    def test_steps_that_are_done_are_not_run_or_asked_about_again(
        self,
    ) -> None:
        machine = self._make_machine()
        machine.missing_configs = ()
        machine.run("apply", answer="y\n")
        num_sudo_calls = len(machine.get_sudo_calls())
        output = machine.run_and_check("apply")
        self.assertIn("everything was already in place", output)
        self.assertEqual(len(machine.get_sudo_calls()), num_sudo_calls)

    def test_step_that_did_not_work_is_reported(
        self,
    ) -> None:
        machine = self._make_machine(failing_package="tester")
        machine.missing_configs = ()
        result = machine.run("apply", answer="y\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("these setup steps are still not done: `set-login-shell zsh` of `zsh`.", result.stdout)
        self.assertEqual(machine.get_links(), _load_home_links(profile_name="ubuntu-mint"))

    def test_temporary_home_never_installs_or_sets_up_anything(
        self,
    ) -> None:
        machine = self._make_machine()
        machine.login_shell_path = None
        output = machine.run_and_check("apply")
        self.assertIn("the home folder is not the real one", output)
        self.assertEqual(machine.get_sudo_calls(), [])
        self.assertEqual(machine.get_links(), _load_home_links(profile_name="ubuntu-mint"))

    def test_no_changes_nothing(
        self,
    ) -> None:
        machine = self._make_machine()
        machine.run("apply", answer="n\n")
        self.assertEqual(machine.get_sudo_calls(), [])
        self.assertEqual(machine.get_files(), {})

    def test_links_only_and_dry_runs_never_ask_or_install(
        self,
    ) -> None:
        machine = self._make_machine()
        machine.run_and_check("--dry-run", "apply")
        self.assertEqual(machine.get_files(), {})
        machine.run_and_check("apply", "--links-only")
        self.assertEqual(machine.get_sudo_calls(), [])

    def test_failed_install_skips_only_its_own_links_and_is_reported(
        self,
    ) -> None:
        machine = self._make_machine(failing_package="zsh")
        result = machine.run("apply", answer="y\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "these could not be installed, so what needs them was not linked: `zsh`.",
            result.stdout,
        )
        self.assertIn("~/.config/tmux", machine.get_links())
        self.assertNotIn("~/.zshrc", machine.get_links())

    def test_link_problem_stops_the_run_before_it_installs(
        self,
    ) -> None:
        machine = self._make_machine()
        (machine.home_dir / ".config").write_text("not a folder")
        result = machine.run("apply", answer="y\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(machine.get_sudo_calls(), [])


class TestUserInterface_GeneratedFiles(unittest.TestCase):

    def setUp(
        self,
    ) -> None:
        self.machine: _TestMachine = _TestMachine(
            test_case=self,
            profile_name="macos",
        )
        self.settings_path: Path = self.machine.project_dir / "configs/editors/zed/settings.json"
        self.source_path: Path = self.machine.project_dir / "configs/editors/zed/settings/terminal.jsonc"

    def _change_settings(
        self,
    ) -> str:
        """Change the generated file the way an editor saves a setting, and return what it holds then."""
        settings = json.loads(self.settings_path.read_text())
        settings["agent_servers"]["claude-acp"]["added_by_zed"] = True
        text = json.dumps(settings)
        self.settings_path.write_text(text)
        return text

    def test_settings_saved_by_the_program_are_never_lost(
        self,
    ) -> None:
        self.machine.run_and_check("apply", "--links-only")
        changed_text = self._change_settings()
        self.source_path.write_text("{}")
        for args in (("check", ), ("apply", "--links-only"), ("link", "zed")):
            with self.subTest(args=args):
                output = self.machine.run_and_check(*args)
                self.assertIn("agent_servers.claude-acp.added_by_zed: only in the file, as true", output)
                self.assertIn("terminal: only in the file", output)
                self.assertEqual(self.settings_path.read_text(), changed_text)

    def test_deleting_the_file_drops_what_the_program_saved(
        self,
    ) -> None:
        self.machine.run_and_check("apply", "--links-only")
        generated_text = self.settings_path.read_text()
        self._change_settings()
        self.settings_path.unlink()
        self.machine.run_and_check("apply", "--links-only")
        self.assertEqual(self.settings_path.read_text(), generated_text)

    def test_new_source_settings_reach_a_file_of_the_older_scripts(
        self,
    ) -> None:
        self.machine.run_and_check("apply", "--links-only")
        settings = json.loads(self.settings_path.read_text())
        shutil.rmtree(self.machine.home_dir / ".local/state")
        self.settings_path.write_text(json.dumps(settings))
        self.machine.run_and_check("apply", "--links-only")
        self.source_path.write_text("{}")
        output = self.machine.run_and_check("apply", "--links-only")
        self.assertNotIn("another program changed it", output)
        self.assertNotIn("terminal", json.loads(self.settings_path.read_text()))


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


class TestCommandTable_Groups(unittest.TestCase):

    def test_every_cmd_is_in_a_group(
        self,
    ) -> None:
        listed_cmds = user_interface.COMMAND_LINE_TOOL.all_cmds
        module_values: list[object] = list(vars(user_interface).values())
        for value in module_values:
            if isinstance(value, manage_cli.Command):
                self.assertIn(value, listed_cmds, value.name)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
