## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import pwd
import unittest

from pathlib import Path
from types import SimpleNamespace
from unittest import mock

## local
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import machine_paths
from system_configs.config_pipeline import setup_steps
from utests.config_pipeline import make_configs

##
## === TEST SUITE
##


class TestSetupSteps_Commands(unittest.TestCase):

    def setUp(
        self,
    ) -> None:
        temporary_dir = make_configs.make_temporary_dir(test_case=self)
        self.config_dir: Path = temporary_dir / "config"
        self.home_dir: Path = temporary_dir / "home"
        self.config_dir.mkdir()
        self.home_dir.mkdir()

    def _get_cmds(
        self,
        *,
        kind: config_manifest.SetupStepKind,
        output: str = "",
        login_shell_path: str = "/bin/bash",
        **arguments: str,
    ) -> list[str]:
        """Return the commands left to run when every query prints `output`."""
        with (
                mock.patch.object(
                    setup_steps,
                    "_query",
                    return_value=output,
                ),
                mock.patch.object(
                    pwd,
                    "getpwuid",
                    return_value=SimpleNamespace(
                        pw_name="tester",
                        pw_shell=login_shell_path,
                    ),
                ),
        ):
            cmds = setup_steps._get_cmds(
                setup_step=config_manifest.SetupStep(
                    kind=kind,
                    arguments=arguments,
                ),
                config_dir=self.config_dir,
                paths=machine_paths.MachinePaths(
                    repo_dir=self.config_dir,
                    links_root=self.config_dir,
                    home_dir=self.home_dir,
                    home_is_real=True,
                ),
            )
        return [" ".join(_cmd) for _cmd in cmds]

    def test_group(
        self,
    ) -> None:
        for output, expected_cmds in (
            ("tester input\n", []),
            ("tester inputs\n", ["sudo usermod --append --groups input tester"]),
        ):
            with self.subTest(output=output):
                cmds = self._get_cmds(
                    kind=config_manifest.SetupStepKind.JOIN_GROUP,
                    output=output,
                    group="input",
                )
                self.assertEqual(cmds, expected_cmds)

    def test_locale(
        self,
    ) -> None:
        for output, expected_num_cmds in (
            ("C\nen_GB.utf8\n", 0),
            ("C\nen_US.utf8\n", 2),
        ):
            with self.subTest(output=output):
                cmds = self._get_cmds(
                    kind=config_manifest.SetupStepKind.GENERATE_LOCALE,
                    output=output,
                    locale="en_GB.UTF-8",
                )
                self.assertEqual(len(cmds), expected_num_cmds)

    def test_service(
        self,
    ) -> None:
        for output, expected_cmds in (
            ("enabled\n", []),
            ("disabled\n", ["systemctl --user enable x.service"]),
            ("", ["systemctl --user enable x.service"]),
        ):
            with self.subTest(output=output):
                cmds = self._get_cmds(
                    kind=config_manifest.SetupStepKind.ENABLE_SERVICE,
                    output=output,
                    service="x.service",
                )
                self.assertEqual(cmds, expected_cmds)

    def test_start_at_login(
        self,
    ) -> None:
        kind = config_manifest.SetupStepKind.START_AT_LOGIN
        cmds = self._get_cmds(
            kind=kind,
            desktop_file="x.desktop",
        )
        self.assertEqual(len(cmds), 2)
        (self.home_dir / ".config/autostart").mkdir(parents=True)
        (self.home_dir / ".config/autostart/x.desktop").touch()
        cmds = self._get_cmds(
            kind=kind,
            desktop_file="x.desktop",
        )
        self.assertEqual(cmds, [])

    def test_desktop_setting(
        self,
    ) -> None:
        for output, expected_num_cmds in (
            ("switch\n", 0),
            ("bring\n", 1),
        ):
            with self.subTest(output=output):
                cmds = self._get_cmds(
                    kind=config_manifest.SetupStepKind.SET_DESKTOP_SETTING,
                    output=output,
                    channel="xfwm4",
                    property="/general/activate_action",
                    value="switch",
                )
                self.assertEqual(len(cmds), expected_num_cmds)

    def test_login_shell(
        self,
    ) -> None:
        for login_shell_path, expected_num_cmds in (
            ("/usr/bin/zsh", 0),
            ("/bin/bash", 1),
        ):
            with self.subTest(login_shell_path=login_shell_path):
                cmds = self._get_cmds(
                    kind=config_manifest.SetupStepKind.SET_LOGIN_SHELL,
                    login_shell_path=login_shell_path,
                    shell="zsh",
                )
                self.assertEqual(len(cmds), expected_num_cmds)

    def test_only_missing_extensions_are_installed(
        self,
    ) -> None:
        (self.config_dir / "extensions.txt").write_text("A.one\nb.two\n")
        cmds = self._get_cmds(
            kind=config_manifest.SetupStepKind.INSTALL_EXTENSIONS,
            output="a.One\n",
            command="code",
            file="extensions.txt",
        )
        self.assertEqual(cmds, ["code --install-extension b.two"])

    def test_only_missing_tmux_plugins_are_cloned(
        self,
    ) -> None:
        (self.config_dir / "plugins.conf").write_text(
            "set -g @plugin 'tmux-plugins/tpm'\n"
            "set -g @plugin 'catppuccin/tmux'\n"
            "# set -g @plugin 'not/used'\n"
            "set -g @continuum-restore 'on'\n",
        )
        (self.home_dir / "plugins/tpm").mkdir(parents=True)
        cmds = self._get_cmds(
            kind=config_manifest.SetupStepKind.CLONE_TMUX_PLUGINS,
            file="plugins.conf",
            target="~/plugins",
        )
        self.assertEqual(
            cmds,
            [f"git clone --single-branch https://github.com/catppuccin/tmux {self.home_dir}/plugins/tmux"],
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
