## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## local
from system_configs.config_pipeline import detect_system_state
from system_configs.config_pipeline import system_state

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
        session_type: str | None,
    ) -> None:
        platform_tags = detect_system_state._get_platform_tags(
            system_name=system_name,
            os_release=os_release,
            session_type=session_type,
        )
        self.assertEqual(platform_tags, expected)

    def test_darwin_is_macos(
        self,
    ) -> None:
        self._ensure_platform_tags_are(
            expected=("macos",),
            system_name="Darwin",
            os_release=None,
            session_type=None,
        )

    def test_arch_on_x11_is_known(
        self,
    ) -> None:
        self._ensure_platform_tags_are(
            expected=("arch-x11",),
            system_name="Linux",
            os_release={"ID": "arch"},
            session_type="x11",
        )

    def test_arch_on_wayland_is_not_known(
        self,
    ) -> None:
        self._ensure_platform_tags_are(
            expected=(),
            system_name="Linux",
            os_release={"ID": "arch"},
            session_type="wayland",
        )

    def test_other_linux_is_not_known(
        self,
    ) -> None:
        self._ensure_platform_tags_are(
            expected=(),
            system_name="Linux",
            os_release={"ID": "ubuntu"},
            session_type="x11",
        )

    def test_linux_without_os_release_is_not_known(
        self,
    ) -> None:
        self._ensure_platform_tags_are(
            expected=(),
            system_name="Linux",
            os_release=None,
            session_type="x11",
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
            candidates=("aur",),
            find_program_fn=find_program,
        )
        self.assertEqual(present_package_managers, ("aur",))
        self.assertEqual(checked_cmds, ["paru"])

    def test_no_candidates_gives_none(
        self,
    ) -> None:
        present_package_managers = detect_system_state._get_present_package_managers(
            candidates=(),
            find_program_fn=lambda _cmd: "/usr/bin/x",
        )
        self.assertEqual(present_package_managers, ())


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
