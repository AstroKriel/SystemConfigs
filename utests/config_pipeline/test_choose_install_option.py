## { U-TEST

##
## === DEPENDENCIES
##

## stdlib
import unittest

## local
from system_configs.config_pipeline import choose_install_option
from system_configs.config_pipeline import config_manifest
from system_configs.config_pipeline import system_profile
from system_configs.config_pipeline import system_state

##
## === FIXTURES
##


def _make_package_option(
    *,
    package_manager: str,
    package: str,
) -> config_manifest.InstallOption:
    return config_manifest.InstallOption(
        when=config_manifest.When(package_manager=package_manager),
        package=package,
    )


def _choose_package_manager(
    *,
    install_options: tuple[config_manifest.InstallOption, ...],
    present: tuple[str, ...] = (),
    profile: system_profile.SystemProfile | None = None,
) -> str | None:
    """Return the package manager of the chosen option; raise if every option was ruled out."""
    if profile is None:
        profile = system_profile.SystemProfile()
    install_option = choose_install_option.choose_install_option(
        install_options=install_options,
        state=system_state.SystemState(
            platform_tags=(),
            package_managers=present,
        ),
        profile=profile,
    )
    if install_option is None:
        raise AssertionError("no install option was chosen.")
    return choose_install_option.get_package_manager(install_option=install_option)


FD_OPTIONS: tuple[config_manifest.InstallOption, ...] = (
    _make_package_option(
        package_manager="brew",
        package="fd",
    ),
    _make_package_option(
        package_manager="pacman",
        package="fd",
    ),
    _make_package_option(
        package_manager="cargo",
        package="fd-find",
    ),
)

MACOS_ONLY_OPTION: config_manifest.InstallOption = config_manifest.InstallOption(
    when=config_manifest.When(platform_tag="macos"),
    kind=config_manifest.InstallKind.CONFIG_ONLY,
)

##
## === TEST SUITE
##


class TestChooseInstallOption_Order(unittest.TestCase):

    def test_preferred_package_manager_wins(
        self,
    ) -> None:
        package_manager = _choose_package_manager(
            install_options=FD_OPTIONS,
            present=("pacman", "cargo"),
            profile=system_profile.SystemProfile(prefer_package_managers=("cargo",)),
        )
        self.assertEqual(package_manager, "cargo")

    def test_first_in_the_manifest_wins(
        self,
    ) -> None:
        package_manager = _choose_package_manager(
            install_options=(
                _make_package_option(
                    package_manager="aur",
                    package="foo",
                ),
                _make_package_option(
                    package_manager="pacman",
                    package="foo",
                ),
            ),
            present=("pacman", "aur"),
        )
        self.assertEqual(package_manager, "aur")

    def test_preferred_package_manager_beats_the_manifest_order(
        self,
    ) -> None:
        package_manager = _choose_package_manager(
            install_options=(
                _make_package_option(
                    package_manager="aur",
                    package="foo",
                ),
                _make_package_option(
                    package_manager="pacman",
                    package="foo",
                ),
            ),
            present=("pacman", "aur"),
            profile=system_profile.SystemProfile(prefer_package_managers=("pacman",)),
        )
        self.assertEqual(package_manager, "pacman")

    def test_missing_package_manager_loses_to_present_ones(
        self,
    ) -> None:
        package_manager = _choose_package_manager(
            install_options=FD_OPTIONS,
            present=("pacman", "cargo"),
        )
        self.assertEqual(package_manager, "pacman")

    def test_package_manager_to_set_up_beats_missing_one(
        self,
    ) -> None:
        package_manager = _choose_package_manager(
            install_options=(
                _make_package_option(
                    package_manager="aur",
                    package="tmux",
                ),
                _make_package_option(
                    package_manager="brew",
                    package="tmux",
                ),
            ),
            profile=system_profile.SystemProfile(package_managers=("brew",)),
        )
        self.assertEqual(package_manager, "brew")

    def test_preferring_an_unlisted_package_manager_changes_nothing(
        self,
    ) -> None:
        package_manager = _choose_package_manager(
            install_options=(
                _make_package_option(
                    package_manager="pacman",
                    package="foo",
                ),
            ),
            present=("pacman",),
            profile=system_profile.SystemProfile(prefer_package_managers=("aur",)),
        )
        self.assertEqual(package_manager, "pacman")


class TestChooseInstallOption_RuledOut(unittest.TestCase):

    def test_only_option_is_kept_when_its_package_manager_is_missing(
        self,
    ) -> None:
        ## the caller needs the option to say which package manager is missing.
        package_manager = _choose_package_manager(
            install_options=(
                _make_package_option(
                    package_manager="brew",
                    package="tmux",
                ),
            ),
        )
        self.assertEqual(package_manager, "brew")

    def test_unrelated_preferences_keep_the_only_option(
        self,
    ) -> None:
        package_manager = _choose_package_manager(
            install_options=(
                _make_package_option(
                    package_manager="aur",
                    package="bar",
                ),
            ),
            profile=system_profile.SystemProfile(
                prefer_package_managers=("brew",),
                exclude_package_managers=("brew",),
            ),
        )
        self.assertEqual(package_manager, "aur")

    def test_excluded_package_manager_is_ruled_out(
        self,
    ) -> None:
        package_manager = _choose_package_manager(
            install_options=(
                _make_package_option(
                    package_manager="pacman",
                    package="foo",
                ),
                _make_package_option(
                    package_manager="aur",
                    package="foo",
                ),
            ),
            present=("pacman", "aur"),
            profile=system_profile.SystemProfile(exclude_package_managers=("pacman",)),
        )
        self.assertEqual(package_manager, "aur")

    def test_other_platform_is_ruled_out(
        self,
    ) -> None:
        install_option = choose_install_option.choose_install_option(
            install_options=(MACOS_ONLY_OPTION,),
            state=system_state.SystemState(
                platform_tags=("linux",),
                package_managers=(),
            ),
            profile=system_profile.SystemProfile(platform_tags=("linux",)),
        )
        self.assertIsNone(install_option)

    def test_no_option_left_gives_none(
        self,
    ) -> None:
        pacman_option = _make_package_option(
            package_manager="pacman",
            package="foo",
        )
        install_option = choose_install_option.choose_install_option(
            install_options=(MACOS_ONLY_OPTION, pacman_option),
            state=system_state.SystemState(
                platform_tags=("linux",),
                package_managers=(),
            ),
            profile=system_profile.SystemProfile(exclude_package_managers=("pacman",)),
        )
        self.assertIsNone(install_option)


##
## === ENTRY POINT
##

if __name__ == "__main__":
    unittest.main()

## } U-TEST
