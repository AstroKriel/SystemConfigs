## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

from unittest import mock

## local
from system_configs.config_pipeline import detect_system_state, system_state
from utests.config_pipeline import make_configs

##
## === TEST SUITE
##


class TestDetectSystemState_PlatformTags(unittest.TestCase):

    def _ensure_platform_tags_are(
        self,
        *,
        expected: tuple[str, ...],
        system_name: str,
        os_release: dict[str, str] | None,
    ) -> None:
        platform_tags = detect_system_state._get_platform_tags(
            system_name=system_name,
            os_release=os_release,
        )
        self.assertEqual(platform_tags, expected)

    def test_darwin_is_macos(
        self,
    ) -> None:
        self._ensure_platform_tags_are(
            expected=("macos", ),
            system_name="Darwin",
            os_release=None,
        )

    def test_arch_is_known(
        self,
    ) -> None:
        self._ensure_platform_tags_are(
            expected=("linux", "arch"),
            system_name="Linux",
            os_release={"ID": "arch"},
        )

    def test_linux_mint_counts_as_ubuntu(
        self,
    ) -> None:
        self._ensure_platform_tags_are(
            expected=("linux", "ubuntu"),
            system_name="Linux",
            os_release={
                "ID": "linuxmint",
                "ID_LIKE": "ubuntu debian",
            },
        )

    def test_unknown_distribution_is_only_linux(
        self,
    ) -> None:
        self._ensure_platform_tags_are(
            expected=("linux", ),
            system_name="Linux",
            os_release={"ID": "gentoo"},
        )

    def test_linux_without_os_release_is_only_linux(
        self,
    ) -> None:
        self._ensure_platform_tags_are(
            expected=("linux", ),
            system_name="Linux",
            os_release=None,
        )


class TestDetectSystemState_PackageManagers(unittest.TestCase):

    def test_present_candidates_keep_their_order(
        self,
    ) -> None:
        program_paths = {
            "pacman": "/usr/bin/pacman",
            "cargo": "/usr/bin/cargo",
        }
        present_package_managers = detect_system_state._get_present_package_managers(
            candidates=("pacman", "aur", "cargo"),
            find_program_fn=program_paths.get,
        )
        self.assertEqual(present_package_managers, ("pacman", "cargo"))

    def test_aur_is_found_through_paru(
        self,
    ) -> None:
        checked_cmds: list[str] = []

        def find_program(
            cmd: str,
        ) -> str | None:
            checked_cmds.append(cmd)
            return "/usr/bin/paru"

        present_package_managers = detect_system_state._get_present_package_managers(
            candidates=("aur", ),
            find_program_fn=find_program,
        )
        self.assertEqual(present_package_managers, ("aur", ))
        self.assertEqual(checked_cmds, ["paru"])

    def test_no_candidates_gives_none(
        self,
    ) -> None:
        present_package_managers = detect_system_state._get_present_package_managers(
            candidates=(),
            find_program_fn=lambda _cmd: "/usr/bin/x",
        )
        self.assertEqual(present_package_managers, ())


class TestDetectSystemState_InstalledConfigs(unittest.TestCase):

    def _ensure_installed_is(
        self,
        *,
        expected: bool,
        detect_text: str,
        found_commands: tuple[str, ...] = (),
    ) -> None:
        manifest_text = f'name = "Zed"\n{detect_text}\n[[install]]\nkind = "config-only"\n'
        inventory = make_configs.make_inventory(
            test_case=self,
            manifest_texts={"zed": manifest_text},
        )
        is_installed = detect_system_state._check_config_is_installed(
            config=inventory["zed"],
            find_program_fn=lambda _cmd: _cmd if _cmd in found_commands else None,
        )
        self.assertIs(is_installed, expected)

    def test_any_command_is_enough(
        self,
    ) -> None:
        self._ensure_installed_is(
            expected=True,
            detect_text='[detect]\ncommand = ["zeditor", "zed"]',
            found_commands=("zed", ),
        )

    def test_missing_command_is_not_installed(
        self,
    ) -> None:
        self._ensure_installed_is(
            expected=False,
            detect_text='[detect]\ncommand = "zed"',
        )

    def test_config_without_detect_is_not_installed(
        self,
    ) -> None:
        self._ensure_installed_is(
            expected=False,
            detect_text="",
        )


class TestDetectSystemState_InstalledPackages(unittest.TestCase):

    def test_output_of_each_package_manager_is_understood(
        self,
    ) -> None:
        ## `lua` is installed, `xdotool` was removed or never there.
        output_by_package_manager = {
            "pacman": "xdotool\n",
            "apt": "installed lua\nconfig-files xdotool\n",
            "brew": "lua 5.4.8\n",
        }
        for package_manager, output in output_by_package_manager.items():
            with (
                self.subTest(package_manager=package_manager),
                mock.patch.object(detect_system_state, "_query_packages", return_value=output),
            ):
                installed_packages = detect_system_state._find_installed_packages(
                    packages=("lua", "xdotool"),
                    present_package_managers=(package_manager, ),
                )
                self.assertEqual(installed_packages, ("lua", ))


class TestDetectSystemState_ChosenPackages(unittest.TestCase):

    def test_packages_are_split_by_where_they_come_from(
        self,
    ) -> None:
        output_by_option = {
            "-Qqen": "lua\nxdotool\n",
            "-Qqem": "foo-bin\n",
        }

        def query_packages(
            *,
            cmd_parts: list[str],
        ) -> str:
            return output_by_option[cmd_parts[-1]]

        with mock.patch.object(detect_system_state, "_query_packages", side_effect=query_packages):
            chosen_packages = detect_system_state._find_chosen_packages(
                present_package_managers=("pacman", "aur"),
            )
        self.assertEqual(
            chosen_packages,
            {
                "pacman": ("lua", "xdotool"),
                "aur": ("foo-bin", ),
            },
        )

    def test_nothing_is_known_without_pacman(
        self,
    ) -> None:
        chosen_packages = detect_system_state._find_chosen_packages(present_package_managers=("brew", ))
        self.assertEqual(chosen_packages, {})


class TestDetectSystemState_ThisMachine(unittest.TestCase):

    def test_runs_on_any_machine(
        self,
    ) -> None:
        ## the result depends on the machine, so only its type is checked.
        state = detect_system_state.detect_system_state()
        self.assertIsInstance(state, system_state.SystemState)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
